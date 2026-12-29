BEGIN IMMEDIATE;

CREATE TABLE IF NOT EXISTS provenance_documents (
    document_id TEXT PRIMARY KEY,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    created_at TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS provenance_versions (
    version_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES provenance_documents (document_id),
    version_number INTEGER NOT NULL CHECK (version_number >= 1),
    parent_version_id TEXT,
    file_name TEXT NOT NULL CHECK (length(trim(file_name)) > 0),
    recorded_at TEXT NOT NULL,
    raw_sha256 TEXT NOT NULL CHECK (
        length(raw_sha256) = 64 AND raw_sha256 NOT GLOB '*[^0-9a-f]*'
    ),
    fingerprint_json TEXT CHECK (fingerprint_json IS NULL OR json_valid(fingerprint_json)),
    UNIQUE (document_id, version_id),
    UNIQUE (document_id, version_number),
    FOREIGN KEY (document_id, parent_version_id)
        REFERENCES provenance_versions (document_id, version_id),
    CHECK (
        (version_number = 1 AND parent_version_id IS NULL)
        OR (version_number > 1 AND parent_version_id IS NOT NULL)
    )
) STRICT;

CREATE TABLE IF NOT EXISTS provenance_changes (
    version_id TEXT NOT NULL REFERENCES provenance_versions (version_id),
    event_id TEXT NOT NULL CHECK (length(trim(event_id)) > 0),
    ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
    event_type TEXT NOT NULL CHECK (length(trim(event_type)) > 0),
    event_json TEXT NOT NULL CHECK (json_valid(event_json)),
    PRIMARY KEY (version_id, event_id),
    UNIQUE (version_id, ordinal)
) STRICT;

CREATE TRIGGER IF NOT EXISTS provenance_validate_previous_version
BEFORE INSERT ON provenance_versions
WHEN NEW.version_number > 1 AND NOT EXISTS (
    SELECT 1 FROM provenance_versions
    WHERE document_id = NEW.document_id
      AND version_id = NEW.parent_version_id
      AND version_number = NEW.version_number - 1
)
BEGIN
    SELECT RAISE(ABORT, 'parent version must immediately precede the new version');
END;

CREATE TRIGGER IF NOT EXISTS provenance_require_change_parent
BEFORE INSERT ON provenance_changes
WHEN EXISTS (
    SELECT 1 FROM provenance_versions
    WHERE version_id = NEW.version_id AND parent_version_id IS NULL
)
BEGIN
    SELECT RAISE(ABORT, 'changes require a parent version');
END;

PRAGMA user_version = 1;
COMMIT;
