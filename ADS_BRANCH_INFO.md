# Game build with our AdMob ads

This branch is the target for the cleaned game build with only the owner's AdMob integration.

- Branch: `game-with-ads`
- Base recovery commit: `e04e8c82b4e6ed90762f1dc03a05bed158ab6e9c`
- Required cleanup: remove the original third-party ad network integrations before adding AdMob.
- Required ad provider: Google Mobile Ads (AdMob) only.
- AdMob App ID: `ca-app-pub-4360353643146045~9588544851`
- Banner unit: `ca-app-pub-4360353643146045/8020312311`
- Rewarded unit: `ca-app-pub-4360353643146045/2360937313`
- Interstitial unit: `ca-app-pub-4360353643146045/6938476578`

Do not retain the original mediation/network SDKs alongside AdMob. Do not mark this branch complete until a rebuilt APK is produced and runtime-tested.

The current repository contains a recovered export from an IL2CPP APK, not a verified complete Unity source project. Ad integration changes must be made in a buildable source project; a static APK scan alone is not proof of removal.
