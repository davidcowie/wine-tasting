# Changelog

## [Unreleased]

- Added optional tasting date, time and description to host setup, saved in `tasting_details.json`.
- Locked tasting-card downloads until all wine names are revealed, and summaries until awards are revealed too.
- Added shared Cowalina Wine Mixer branding to keepsake images alongside the tasting name.
- Added separate host controls to reveal or hide tasting awards after results are published.
- Added expandable results navigation for wines and tasters, with a mobile slide-out menu.
- Added a tooltip explaining the wine value score.
- Taster score summaries now show the wine name and letter after reveal.
- Shared responsive page layout, wine-themed styling and locally bundled fonts and Bootstrap.
- Restored Cowalina Wine Mixer branding and added a playful dashboard illustration.

## [v0.0.2] - 2026-31-12

### Added

- Host-controlled setup, tasting, publication and completion stages.
- Mobile-friendly wine setup and individual or reveal-all controls.
- Waiting screen while participants await published results.
- Developer sandbox with seven repeatable browser-testing scenarios.
- Python dependency requirements and Windows environment setup instructions.
- Automated tests for the event lifecycle, event selection and grape normalization.
- Hosting instructions and future plans for cross-event tracking.
- Downloadable PNG tasting cards with personal ratings, group averages, personality traits and picks.
- Downloadable event summary PNG with rankings, group statistics and tasting awards.
- Keepsakes follow the host's wine-name reveal settings.

### Changed

- Calculate results at publication so rankings and personal statistics remain stable.
- Launch the Flask app through `main.py`.
- Share event selection across the CLI, environment and analysis, retaining `test3` as the default.
- Normalize grape labels to lowercase and consistent whitespace.
- Provide a neutral personality fallback and handle awards with limited rating data.

## [v0.0.1] - 2025-12-12

### Added

- Initial release.
