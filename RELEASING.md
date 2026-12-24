# Making a release

Each release is one HTML file and its SHA-256.

1. Check every phone number and source link in `content/nyc/guide.toml`, then
   update the `reviewed` dates. If the evacuation center data has changed, save a
   new copy under `data/nycem` and run `tools/import_nycem.py`.
2. Have a fluent Spanish speaker read `content/nyc/es.toml` against
   `content/nyc/en.toml`, line by line.
3. Update the version, build the file and run the tests:

   ```bash
   lifeline build content/nyc --out out/lifeline-nyc-<version>.html
   python -m pytest
   python tools/check_publication.py
   ```

   Put the new hash in `content/nyc/expected.sha256`.
4. Go through the page in both languages with only a keyboard, then with
   VoiceOver on a Mac and an iPhone.
5. Tag the commit. Build the file again from a fresh clone of the tag and check
   that the hash matches.
6. Attach the HTML file and `SHA256SUMS` to the GitHub release, then download the
   file and check the hash once more.

Publish a new version before the `review_by` date in `content/nyc/guide.toml`.
After that date, saved copies show a warning.
