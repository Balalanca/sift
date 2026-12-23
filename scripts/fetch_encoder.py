"""Developer build step. Download public model files only after explicit invocation."""

import httpx
from sift.encoder import FILES, REVISION, ROOT, valid


def main() -> None:
    for name, meta in FILES.items():
        file = ROOT / name
        file.parent.mkdir(parents=True, exist_ok=True)
        if valid(file, meta):
            continue
        partial = file.with_suffix(".part")
        url = f"https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/{REVISION}/{name}"
        with httpx.stream("GET", url, follow_redirects=True, timeout=90) as r:
            if r.status_code != 200:
                raise RuntimeError(f"Download failed ({r.status_code})")
            with partial.open("wb") as stream:
                for chunk in r.iter_bytes(1024**2):
                    if stream.tell() + len(chunk) > meta[0]:
                        raise ValueError("Oversized model")
                    stream.write(chunk)
        if not valid(partial, meta):
            raise ValueError("Model verification failed")
        partial.replace(file)
        print("Verified", file.name)


if __name__ == "__main__":
    main()
