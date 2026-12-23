# Sift 0.6.1 • Windows x64 preview

The setup executable and portable ZIP each contain the full local engine, multilingual encoder, English topic graph and matching extension. Choose one. The small extension ZIP is for a browser using an existing 0.6.1 engine. Extract it before choosing Load unpacked.

* YouTube feedback uses one compact emerald control with a gold selection state. The ellipsis opens more actions and Undo. Reload existing watch tabs after updating the extension.
* The installer registers a native messaging host for Sift in Edge and Chrome. Opening Sift or submitting feedback can launch the local engine invisibly. Automatic sessions exit after two idle minutes. The portable ZIP still needs manual startup.
* Full view opens the current section in a separate tab. Atlas supports magnification and local label corrections.
* Discover, Atlas, Watchlist, Settings and watch-page feedback now share a green and gold design. The extension includes a matching toolbar icon.
* Refresh picks rotates local selections even during online cooldowns. Earlier suggestions can fill familiar slots, marked Shown earlier. The immediately previous selection is excluded. Find fresh picks checks for unseen videos first. When needed it ranks a broad Hacker News video index locally before checking shortlisted IDs with YouTube. These IDs may indicate interests. Starter examples are separated from matches. New picks appear first. Exploration allocates whole slots to unfamiliar subjects based on local similarity estimates. Short refills leave unused slots empty. If a refresh finds nothing, the previous selection remains. Sift stops on refused metadata requests and remembers the refused link for one day.
* The Atlas groups repeated English titles under specific subjects. Click a group to inspect the evidence and its subtopics. Every supported subject appears in the overview. Bubble area reflects recent distinct videos, with a minimum size for small subjects. Raw imported history is preserved. English detection uses titles and available language tags, so it cannot guarantee the spoken language.
* Search YouTube on demand with a public topic. The free preview shares ten new searches per Pacific day, up to three per installation. Results stay separate from the local model. See the [privacy policy](https://github.com/Balalanca/sift/blob/main/extension/public/privacy.html) and [YouTube terms](https://www.youtube.com/t/terms).
* Draft a topic locally, edit it and search in a separate tab. Community searches can check older pages after exhausting recent results.
* Filter Watchlist by title or creator. Save all preferences together and turn off thumbnail requests for text-only local cards.
* Reimport unchanged history on the same UTC day without retraining. Review model details in Settings. Ranking uses vectorized constraints.
* Open a translucent Atlas cell to see recurring subtopics, monthly activity and the last matching day. Use Overview to return.
* Open long imports in their own tab, undo recent decisions and compare models locally in Settings.
* Feedback controls retry briefly when YouTube renders the video header late.

Read [installation, upgrade, privacy and removal instructions](https://github.com/Balalanca/sift/blob/main/docs/INSTALLATION.md). Compare Get-FileHash -Algorithm SHA256 with SHA256SUMS.txt obtained from a trusted source. Hashes identify files. They do not authenticate the publisher.

The binaries are unsigned. The browser requires Developer mode. Testing has focused on Windows 11 x64. Real-world relevance and long-term reliability remain unverified. Discovery depends on available independent descriptions and community links. Online service availability can change. Topic names, language and creator matches are estimates. Replay may have too few matching titles. No guarantee of improved viewing satisfaction.
