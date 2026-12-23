# Sift privacy

Chrome and Edge share one local Windows profile. Anyone using the same Windows account can see it. Use Settings → Import & data to export or delete it. Removing Sift leaves the profile in place. Keep your exports and Takeout archives private.

The Windows installer registers a native host for Sift. Opening Sift or sending feedback can start the local engine. The extension uses native messaging to launch it and communicates with it on this device.

Preview 0.9.7 · Sift is an independent project. Its optional Search YouTube feature uses YouTube API Services. Using this feature binds you to the [YouTube Terms of Service](https://www.youtube.com/t/terms). See the [Google Privacy Policy](https://policies.google.com/privacy).

## On this computer

Your imported viewing history, interests, recommendations, preferences, saved videos and feedback stay in your Windows profile. The extension adds buttons on YouTube. When clicked, they send the video ID, title, creator and choice to your local engine. Sift does not monitor playback or request Google account access. Other users of this Windows account may access your data.

## Optional YouTube search

Leave the box unchecked to use local discovery without this service. Consent lasts only while this search form stays open. Offline ideas can use local interest labels. Selecting a draft fills the text field without sending a query. Use public topics only. Each submitted topic goes through Sift’s Cloudflare Worker. It uses a random installation credential stored locally for up to 30 days. Cloudflare sees connection information including your IP address. Sift uses daily digests of network addresses for registration limits and stores credential digests for abuse prevention. Expired entries are cleared on subsequent registrations.

Optional older uploads send a recurring public channel ID and a page token to the Sift gateway, which looks up its public uploads playlist and video metadata on YouTube. This can reveal interests. Sift keeps these recommendations locally for up to 28 days of active use. Turn this off in Settings. Search is separate.

The gateway sends uncached topics to Google with the developer’s API key. It shares results across matching searches using topic digests, with a daily reset and a storage cleanup alarm within 24 hours. Digests and results can reveal topics. No profile, feedback or watch history accompanies these searches. Sift does not train on API results. Closing the popup discards displayed search results.

## English audio checks

When enabled at 100% exploration, Sift sends shortlisted public video IDs through its Cloudflare Worker to the YouTube Data API. These can reveal interests. The Worker uses the same installation credential as search, with a separate request allowance. The language check uses YouTube’s default audio label. Missing labels are excluded. Results expire locally after 24 hours and are not used for training.

## Other connections

Local cards can load thumbnails from YouTube. Community searches send a topic to Hacker News search and check public IDs with YouTube. Refresh picks ranks suggestions locally. If automatic refills are enabled, saving preferences or refreshing can fetch a public title index from Hugging Face and public YouTube channel feeds in the background. General channel checks use a random order independent of your profile. “Find new channels for my interests” checks public channel feeds based on matches to repeated subjects. “Check channels I watch regularly” uses public channel IDs from Takeout. Each option can be disabled independently. YouTube receives these IDs and may infer interests. Sift sends no watch dates, ratings or private history files. At 100% exploration, new refill runs skip these personalised lookups. The providers see your IP address. Disable automatic refills and thumbnails for local-only browsing. The starter index for these refills uses filtered metadata from [sushan98’s YouTube Creative Commons collection](https://huggingface.co/datasets/sushan98/youtube-creative-commons-15k) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Find fresh picks can retrieve fixed public index pages, rank their titles on this device and send shortlisted public video IDs to YouTube for availability and creator checks. Those IDs may suggest interests. Optional related search contacts Wikipedia and Wikidata. Checking availability sends up to ten saved IDs to YouTube. Sites you visit and third parties may process your IP address and use cookies or similar technologies under their own policies. See [Cloudflare privacy](https://www.cloudflare.com/privacypolicy/).

## Your controls

In Settings, clear Load thumbnails from YouTube and save preferences to prevent future image requests on local recommendation and Watchlist cards. Watchlist filtering runs on this computer.

To stop sharing, stop using online search. Settings lets you export your profile or delete local data including the credential. Deletion leaves downloads, exports and remote caches with their own retention periods. Removing Sift preserves the local profile. For privacy questions contact [the project maintainer](https://github.com/Balalanca/sift/issues). Issues are public. Never post credentials or personal data.
