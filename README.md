# Capirotro Kodi Repository

This repository hosts the MovieBox and RareAnimes Kodi add-ons from the ZIP packages in the repository root.

## Repository installer

After GitHub Pages is enabled for the `main` branch and the first build finishes, install this file in Kodi:

`https://capirotro.github.io/kodi-movie/zips/repository.carbonx/repository.carbonx-1.0.0.zip`

In Kodi, select **Add-ons → Install from ZIP file**, choose the downloaded repository ZIP, then open **Install from repository → Capirotro Kodi Repository**.

## Hosting URL

`https://capirotro.github.io/kodi-movie/`

## Publishing an add-on update

1. Build a new installable ZIP with the add-on's top-level folder and its `addon.xml`.
2. Ensure the filename is exactly `<addon-id>-<version>.zip` and that the version inside `addon.xml` matches.
3. Upload the ZIP to the root of this GitHub repository and commit it to `main`.
4. The GitHub Actions workflow extracts the manifest, creates `zips/<addon-id>/<addon-id>-<version>.zip`, and regenerates `addons.xml` and its MD5 file.

Keep older versioned ZIPs in the repository if you want users to retain access to previous releases.

## GitHub Pages setup

In **Settings → Pages**, set **Deploy from a branch**, choose branch **main** and folder **/(root)**, then save. Wait for the first Pages deployment and the **Build Kodi repository** workflow to complete.

## Compatibility

The build validates each ZIP's top-level add-on ID, filename, version, and embedded `addon.xml`. Kodi compatibility and the add-ons' runtime dependencies must still be tested in Kodi.
