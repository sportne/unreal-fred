# Fredericksburg architecture library

[Open the library](Architecture.blend) · [Shared asset index](../../data/library.json)

The library holds eight reusable architectural objects and 27 material assets. Geometry is in meters, Z is up and the finished face points toward local −Y. Object positions in the library do not affect placements in the building.

For a block of similar houses, see [how to choose an assembly](../../BLOCK_WORKFLOW.md#choose-the-residential-assembly) and [how to adapt the parts](../../practices/houses.md).

## Reuse in Blender 5.2

- **Without changing preferences**, open your destination file. Choose **File → Link**, browse into `Architecture.blend`, then select an entry under **Mesh** or **Material**. Keep relative paths enabled. For a mesh, assign the linked data to a local mesh object in Object Data Properties. This leaves the transform editable while the geometry and its materials follow the library. For example, create a plane at the desired pivot and choose `SM_SixLight` from its mesh data dropdown.
- **With the Asset Browser**, add the **Art/Library** folder under **Edit → Preferences → File Paths → Asset Libraries**. The folder must contain both the blend and [catalog file](blender_assets.cats.txt). Choose that library in an Asset Browser and select a catalog such as Windows. Drag an object into your scene. A linked object can require a library override to edit its transform. Use the linked mesh workflow above when you want a local object per placement. Appending creates an independent copy.
- Keep the [assembly](../Caroline922.blend) and this folder in their existing relative locations. In the supplied assembly the object names belong to the building, while the mesh names match [the shared index](../../data/library.json). The placement origins vary by part. For example, the segmental arch pivots at its spring line center. Test the fit against the actual opening, especially for trim and projecting sills.

## Edit and rebuild

Edit a shared object in **Edit Mode** in the library file, preserving its mesh name, scale and origin. Keep material asset names and their Principled BSDF base values intact unless intentionally changing the finish. Save the library and reopen the building to reload links. All linked placements in Blender receive the change. Appended copies remain independent. To create a distinct variant for this building, make its mesh local and single-user, give it a unique `SM_C922_` name and keep its materials linked.

To export your edited [building](../Caroline922.blend) from the repository root, run the following in PowerShell. The exporter writes [Caroline922.json](../Caroline922.json). Apply scale and modifiers before export. Placements support translation and rotation around Z. Materials transfer base color, roughness and metallic values only.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $blender -b Art/Caroline922.blend --python-exit-code 1 -P tools/phase3/export.py
```

To regenerate the assembly from the [procedural layout](../../tools/phase3/build.py), use the separate command below. **This replaces local building edits.** The shared library stays intact.

```powershell
& $blender -b --factory-startup --python-exit-code 1 -P tools/phase3/build.py
```

A checkout includes the published library. To seed a missing library, append `-- --publish-library` to the regeneration command. This refuses to replace an existing library. The separate `-- --replace-library` option backs up the current library and catalog under `Saved/library` and replaces both with procedural definitions. Save independent edits elsewhere first.

## Unreal publication

The [building importer](../../tools/unreal/import_3a.py) updates building-specific assets and placements. It reads the published shared library and stops if an asset is missing, its path redirects or its source signature differs.

Publish shared changes manually. Re-export the linked building, check affected users in Unreal’s Reference Viewer and back up their packages. Update the canonical shared assets in Unreal and confirm geometry, material slots and parameters. Set `Library_Source` metadata using the importer’s `digest` of each updated mesh record or material parameter list. Save the packages before [rebuilding the level](../../README.md#edit-and-rebuild-the-existing-market-square-pilot).
