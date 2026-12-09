# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-09

### Added

- Added typed missing-context errors for user, tenant, and app context.
- Added string enums for repository options while retaining supported legacy
  string values.

### Changed

- **Breaking:** Removed `Pager.get_page_info()`, `set_page_number()`, and
  `initial_default_val()`; use the dataclass fields directly.
- **Breaking:** `delete_audit()` and repository batch-delete methods now return
  scalar `bool` or `int` values instead of two-element tuples.
- **Breaking:** `SnowflakeID` now accepts only integers and decimal strings in
  the signed BSON Int64 range.
- **Breaking:** Mongo entity-construction `TypeError` exceptions now propagate
  instead of falling back to raw documents.
- **Breaking:** Unknown repository option values now raise `ValueError`.
- Tightened Mongo collection and result contracts around the native PyMongo
  attribute names and `upserted_id`.

### Fixed

- Made the Mongo collection protocol compatible with native PyMongo method
  signatures by treating repository payload arguments as positional-only.
- Resolved generic `Entity[SnowflakeID]` types when parsing feed cursor tokens.
- Kept Snowflake ID equality and hashing consistent with its string value.
- Made the enabled soft-delete option explicit so context-level configuration
  is not lost during option merging.
- Prevented repository option setters from mutating options inherited by nested
  context scopes and child async tasks.

### Migration

- Replace `pager.get_page_info()` with direct access to `page_size`, `page_num`,
  and `page_token`.
- Replace tuple unpacking such as `deleted_count, _ = ...` with the returned
  scalar value.
- Catch `ValidationError` to retain broad compatibility, or catch the new
  missing-context subclasses when context-specific handling is required.
