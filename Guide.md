# Terra Atlas • World edition 1.0.0

Double-click **Play Terra Atlas.cmd**. Keep the launcher, **TerraAtlas.pyw** and **TerraAtlas.json** together. If you downloaded a ZIP, extract it first. The launcher calls the installed Python windowed interpreter. You can also run `python TerraAtlas.pyw` from this folder. Python 3.13, Tkinter, Pillow and NumPy are installed on the original Windows PC. Play is offline and scores last for the current round.

## Try a round

1. Choose Flags, Europe and 5 cards. Click **Start practice**.
2. Drag the flag from the right panel. Its image fills the country under your pointer, rotating to suit tall shapes. Release inside the country to answer. A single click also works.
3. Use the wheel or + and − to zoom up to 12×. Drag the map or use the arrow keys to move. Drag the globe to rotate it. To see Antarctica from the starting view, drag the globe upward. Small places have dots and enlarged previews. Zoom in where dots overlap.
4. A wrong answer shows what you selected. **Hint** centers an orange ring on the answer. **Reveal** shows the solution. Press Enter after an answer to continue. Escape returns to setup and ends the current round.
5. Only unaided first attempts count toward the score. Choose **Retry missed cards** to repeat anything you missed, hinted or revealed.

## Activities

- **Flags** uses 4∶3 reference artwork. The shape of a country clips the design, so a symbol near an edge can disappear. The reference image stays on the right.
- **Country names** asks you to locate a named place. Move across the map to preview shapes and click to select.
- **Country puzzle** starts with the continent silhouette. Drag each outline into its region. Pieces snap into place. Choose **All** to complete the continent. **Outlines only** hides names on the pieces.
- **Physical features** has independent switches for 25 rivers, 24 mountain ranges and highlands, 25 lakes, 12 deserts and 16 volcanoes. Click a colored dot or a river line. A short fact appears after each solution. The dots are representative locations, not area boundaries. River lines show generalized courses and may omit headwaters or branches.
- **Landmarks** includes 225 illustrated cards. Match the pictured scene to a country. A named viewpoint or bank distinguishes shared sites. Artwork is AI-generated and stylized. Details may differ from real structures. 

## Map coverage

The flat world map has 199 playable places. The globe adds Antarctica, a continent with an unofficial blue-and-white emblem. The collection includes 193 UN members, Palestine, Vatican City, Kosovo, Taiwan, Greenland, Western Sahara and Antarctica. These are study targets, without a position on sovereignty. Six continent views use broad regional groupings. Russia is included in both Europe and Asia. Türkiye and Cyprus are grouped with Asia. Out-of-region land appears gray. Highlighting a country can also highlight its overseas areas.

The flat maps stretch latitude for legibility. Shapes, borders, river courses and lake levels are generalized. Some small islands are omitted or represented by a dot. Use the globe for polar geography. The separate US and in-depth Europe editions are future work.

## JSON and Python

**TerraAtlas.json** is a UTF-8 data pack. You can load a compatible edited copy with `python TerraAtlas.pyw MyAtlas.json`. Keep a backup when editing. Opening a JSON file in a text editor shows the data. The game engine runs the activities.

- `places` is keyed by two-letter place codes. Each entry contains a name, region, internal point, main polygon area in square degrees, polygons and base64 PNG flag.
- Coordinates are [longitude, latitude] in degrees. Each polygon contains an exterior ring followed by zero or more interior rings. `context` contains unscored outlines. `lakes` contains simplified water outlines.
- `features` gives names, kinds, regions, representative points, learning facts and optional river polylines.
- `landmarks` pairs a name and place code with a base64 JPEG. `cover` is a base64 JPEG. No separate art folder is needed.
- When editing, keep the same field names, activity order, codes and region keys. Add cards by following the existing record format. Keep the original place list because the engine uses a fixed color index. Header counts in the Python interface are for this edition.
- On another Windows computer, install Python 3.13 with Tkinter and run `python -m pip install Pillow numpy` followed by `python TerraAtlas.pyw` from the extracted folder. The build was tested with Pillow 12.2 and NumPy 2.5. The source uses Windows fonts.

## Updates

Choose **Check for updates**. Select **Yes** for a local release file or **No** to paste an HTTPS address for one. The included **release.json** reports version 1.0.0. A publisher can post a future file with the same app name, three-part version and notes. No public feed is configured. The checker compares versions and displays notes only. It does not install software.

## Data and references

Geography uses simplified [Natural Earth countries](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/), [rivers](https://www.naturalearthdata.com/downloads/50m-physical-vectors/50m-rivers-lake-centerlines/) and [lakes](https://www.naturalearthdata.com/downloads/50m-physical-vectors/50m-lakes-reservoirs/). Flags are adapted from [flag-icons](https://github.com/lipis/flag-icons) 7.5.0. The license is included in the data pack and notices. Further reading includes [USGS plate tectonics and volcanoes](https://pubs.usgs.gov/gip/volc/tectonics.html) and [National Geographic on rain shadows](https://education.nationalgeographic.org/resource/rain-shadow/).
