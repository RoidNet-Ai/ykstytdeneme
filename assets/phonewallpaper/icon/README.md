# phonewallpaper icon set - fan concept

Branch staging for the new icon direction chosen by the owner: three of the app's own wallpapers fanned as cards, the front rose card dominant, no phone and no device frame.

Manifest (all PNG, sRGB, no transparency on the flat sizes):

- icon-1024.png - master / Apple marketing
- icon-512.png - Play store icon
- icon-384 / 192 / 180 / 167 / 152 / 144 / 120 / 114 / 96 / 87 / 80 / 76 / 72 / 60 / 58 / 57 / 48 / 40 / 32 / 29 / 20 / 16 - launcher and AppIcon ladder
- adaptive/foreground-1024.png - art inside the 72dp safe zone of the 108dp canvas, alpha preserved
- adaptive/background-1024.png - the ground alone
- adaptive/composite-1024.png - foreground over background; verified byte-identical to the layers composed, 0 differing bytes
- adaptive/monochrome-1024.png - single-colour themed layer, card silhouettes on alpha
- masks/mask-checks.png - circle and squircle masks at 96, 48 and 32, for the flat icon and for the adaptive composite
- compare/icon-A-1024.png and compare/icon-B-1024.png - the two side-card treatments
- compare/48px-A-vs-B.png - both at 48 px on light and dark, which is the size the difference shows at

Variant B (icon-1024.png) is the set: the side cards are lifted in brightness with a light rim on their edges so the stack still reads at 48 px. Variant A is the earlier darker treatment, kept for comparison only.

Nothing here has been uploaded to either store.