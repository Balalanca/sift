"""Release acceptance test. Only run on disposable GitHub Windows hosts."""

import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

if __name__ != "__main__" or not (
    sys.platform == "win32"
    and os.getenv("GITHUB_ACTIONS") == "true"
    and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted"
    and os.getenv("GITHUB_REPOSITORY") == "Balalanca/sift"
):
    raise SystemExit("Requires a disposable hosted Sift runner")

import winreg

from playwright.sync_api import sync_playwright
from pywinauto import Application, Desktop, clipboard

CHANNEL = sys.argv[1]
assert CHANNEL in ("chrome", "msedge")
BROWSER = "edge" if CHANNEL == "msedge" else "chrome"
ROOT = Path(os.environ["LOCALAPPDATA"])
APP = ROOT / "Programs" / "Sift"
DATA = ROOT / "Sift" / "profile.sqlite3"
EXT = APP / "extension"
REPO = "https://github.com/Balalanca/sift"
SETUP = "Sift-0.9.7-Setup.exe"
URL = f"{REPO}/releases/download/v0.9.7-setup.3-preview/{SETUP}"


def verify(path, checksums):
    (expected,) = [
        row.split()[0] for row in checksums.splitlines() if row.endswith("  " + SETUP)
    ]
    with path.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == expected


ID = "aclfadmiahemgelnmdbjdpbipdnceiap"
popup = f"chrome-extension://{ID}/popup.html"
stage = "Clean Windows profile"


def step(name):
    global stage
    stage = name
    print(name, flush=True)


def until(test, seconds=30):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        result = test()
        if result:
            return result
        time.sleep(0.35)
    raise TimeoutError(stage)


def listening():
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", 49321)) == 0


def install(path):
    step("Unsigned installer launch")
    process = subprocess.Popen([str(path)], cwd=path.parent)
    app = Application(backend="win32").connect(process=process.pid, timeout=30)
    wizard = app.window(class_name="#32770", title_re=".*Sift.*")
    wizard.wait("visible", timeout=35)
    step("Installer screen and default copy option")
    button = wizard.child_window(control_id=1, class_name="Button")
    button.wait("ready", timeout=15)
    assert "install" in button.window_text().lower(), button.window_text()
    copy = wizard.child_window(
        title_re="Copy the extension folder path.*", class_name="Button"
    )
    assert copy.get_check_state() == 1
    step("Install using defaults")
    button.click()
    step("Automatic in-installer guide")
    again = wizard.child_window(title="Copy path", class_name="Button")
    again.wait("ready", timeout=140)
    for n in range(1, 5):
        wizard.child_window(title_re=rf"^{n}\. .*", class_name="Static").wait(
            "visible", timeout=8
        )
    path_box = wizard.child_window(class_name="Edit", visible_only=True)
    assert path_box.window_text() == str(EXT)
    assert clipboard.GetData() == str(EXT)
    step("Copy path again")
    import win32clipboard

    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardText("synthetic marker", 13)
    finally:
        win32clipboard.CloseClipboard()
    again.click()
    until(lambda: clipboard.GetData() == str(EXT), 8)
    assert process.poll() is None
    step("Close guide")
    button.wait("ready", timeout=10)
    button.click()
    assert process.wait(timeout=20) == 0
    print(
        f"::notice title={CHANNEL}::All four instructions visible and both clipboard checks passed"
    )
    assert (EXT / "manifest.json").is_file()
    assert (APP / "Setup.html").is_file()
    step("Copied extension path")
    assert clipboard.GetData() == str(EXT)
    step("Installed native host")
    for vendor in (r"Microsoft\Edge", r"Google\Chrome"):
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            rf"Software\{vendor}\NativeMessagingHosts\app.sift.engine",
        ) as key:
            assert Path(winreg.QueryValueEx(key, "")[0]) == APP / "native.json"
    assert not listening() and not DATA.exists()


def profile(pw, folder):
    return pw.chromium.launch_persistent_context(
        folder,
        channel=CHANNEL,
        headless=False,
        accept_downloads=True,
        ignore_default_args=[
            "--disable-extensions",
            "--disable-component-extensions-with-background-pages",
        ],
    )


def download(page, folder):
    step("Public GitHub README")
    page.goto(REPO, wait_until="domcontentloaded", timeout=60000)
    link = page.get_by_role(
        "link", name="Download Sift for Chrome and Edge", exact=True
    ).first
    link.wait_for(timeout=30000)
    assert link.evaluate("(node)=>node.href") == URL
    step("Download from README")
    with page.expect_download(timeout=90000) as event:
        link.click(timeout=65000)
    path = folder / SETUP
    event.value.save_as(path)
    step("Published installer integrity")
    with urlopen(URL.replace(SETUP, "SHA256SUMS.txt"), timeout=30) as resp:
        verify(path, resp.read().decode("ascii"))
    return path


def add_extension(page):
    step("Installed local setup guide")
    page.goto((APP / "Setup.html").as_uri())
    assert page.get_by_label("Sift extension folder").input_value() == str(EXT)
    step("Browser extensions manager")
    page.goto(f"{BROWSER}://extensions/")
    page.bring_to_front()
    step("Developer mode")
    dev = (
        page.get_by_role("switch", name=re.compile("developer mode", re.IGNORECASE))
        .or_(
            page.get_by_role(
                "checkbox", name=re.compile("developer mode", re.IGNORECASE)
            )
        )
        .or_(page.locator("#devMode, #dev-switch"))
        .first
    )
    dev.wait_for(timeout=15000)
    if dev.get_attribute("aria-checked") != "true" and not dev.evaluate(
        "e=>!!e.checked"
    ):
        dev.click()
    step("Load unpacked")
    load = (
        page.get_by_role("button", name=re.compile("Load unpacked", re.IGNORECASE))
        .or_(page.get_by_text("Load unpacked", exact=True))
        .first
    )
    load.click(timeout=15000)
    step("Select extension directory")
    desk = Desktop(backend="win32")
    picker = desk.window(
        class_name="#32770",
        title_re="(?i).*(extension directory|select folder|extension folder).*",
    )
    picker.wait("visible", timeout=20)
    import psutil

    assert psutil.Process(picker.process_id()).name().lower() == CHANNEL + ".exe"
    edit = picker.child_window(control_id=1152, class_name="Edit")
    edit.wait("ready", timeout=10)
    assert clipboard.GetData() == str(EXT)
    step("Paste the exact installer path")
    edit.type_keys("^a^v")
    until(lambda: edit.window_text() == str(EXT), 6)
    confirm = picker.child_window(control_id=1, class_name="Button")
    confirm.click()
    time.sleep(1)
    if picker.exists(timeout=1):
        assert edit.window_text().lower() in (str(EXT).lower(), "extension")
        confirm.click()
    picker.wait_not("visible", timeout=15)
    step("Sift listed by browser")
    page.get_by_text("Sift", exact=True).first.wait_for(timeout=18000)
    assert not listening()


def exercise(page):
    step("Native launch from the installed extension")
    page.goto(popup)
    page.get_by_text("Try the starter collection", exact=True).wait_for(timeout=35000)
    with urlopen("http://127.0.0.1:49321/health", timeout=4) as health:
        assert json.load(health)["version"] == "0.9.7"
    assert DATA.is_file()
    step("Import synthetic history")
    page.get_by_label("Watch history JSON or Takeout ZIP").set_input_files(
        "fixtures/synthetic/views.json"
    )
    page.get_by_text("Enable automatic refills", exact=True).wait_for(timeout=90000)
    assert not page.get_by_label("Include channels I watch regularly").is_checked()
    step("Atlas")
    page.get_by_text("Atlas", exact=True).click()
    page.locator(".map circle").first.wait_for()
    page.get_by_text("Discover", exact=True).click()
    page.get_by_text("Import a local catalogue", exact=True).click()
    step("Local catalogue")
    page.get_by_label("Independent video catalogue").set_input_files(
        "fixtures/synthetic/catalogue.json"
    )
    page.get_by_text("Added 15 of 15", exact=False).wait_for()
    page.get_by_text("Discover", exact=True).click()
    page.get_by_text("Try 75% exploration", exact=True).click()
    page.get_by_text("Updated for 75% exploration.", exact=True).wait_for(timeout=60000)
    step("Rate recommendation")
    page.get_by_text("For me", exact=True).first.click()
    page.locator("#notice").filter(has_text="Rated For me").wait_for()
    page.locator('article button[aria-pressed="true"]').first.wait_for()
    step("Save recommendation")
    page.get_by_text("Save", exact=True).first.click()
    page.get_by_text("Remove", exact=True).first.wait_for()
    page.locator("body:not(.starting) article").first.wait_for(timeout=35000)
    page.get_by_text("Watchlist", exact=True).click()
    page.get_by_label("Filter saved videos").wait_for()
    return page.locator("article a").first.get_attribute("href")


def test(pw, folder):
    assert not APP.exists() and not DATA.exists() and not listening()
    user = folder / "browser"
    step("Start real browser")
    ctx = profile(pw, user)
    page = ctx.pages[0]
    print(page.evaluate("navigator.userAgent"))
    if os.getenv("SIFT_CANDIDATE") == "1":
        step("Candidate integrity")
        path = Path("assets").resolve() / SETUP
        verify(path, (path.parent / "SHA256SUMS.txt").read_text(encoding="ascii"))
    else:
        path = download(page, folder)
    install(path)
    add_extension(page)
    page.route("https://**/*", lambda route: route.abort())
    first = exercise(page)
    assert first and "example" in first
    ctx.close()
    step("Restart browser with the same profile")
    ctx = profile(pw, user)
    page = ctx.pages[0]
    page.route("https://**/*", lambda route: route.abort())
    page.goto(popup)
    page.locator("body:not(.starting) article").first.wait_for(timeout=35000)
    page.get_by_text("Watchlist", exact=True).click()
    page.get_by_label("Filter saved videos").wait_for()
    assert page.locator("article a").first.get_attribute("href") == first
    ctx.close()
    step("Completed")


try:
    with sync_playwright() as pw:
        test(pw, Path(tempfile.mkdtemp(dir=os.environ["RUNNER_TEMP"])))
except Exception as error:
    detail = str(error).splitlines()[0][:170] if str(error) else "check failed"
    detail = re.sub(r"https?://\S+", "[URL]", detail).replace("%", "%25")
    print(f"::error title={CHANNEL} - {stage}::{type(error).__name__} {detail}")
    raise
