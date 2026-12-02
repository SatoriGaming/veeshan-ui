# Reference files

Daybreak files that aren't part of the Baseline skin but explain what the client accepts. They're never copied into the build.

- `SIDL.xml`: the client's UI schema, from `<EQL folder>\uifiles\default\SIDL.xml`. It lists every element and property a skin file may use. Check it before adding a Restyle Rule or editing an Owned File with a tag the Baseline doesn't already use. Refresh it when you import a new Baseline.

Known limits found here:
- List column headers (`ListboxColumn`) have no text color property. The blue header text is drawn by the client and can't be changed by a skin.
