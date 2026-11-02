"""Checks that the paths of the config module point to existing data."""

from usc_rag import config


def test_data_directories_exist():
    for directory in (
        config.DATA_DIR,
        config.CURRENT_DIR,
        config.SCANNED_DIR,
        config.EXCLUDED_DIR,
    ):
        assert directory.is_dir(), f"Missing directory: {directory}"


def test_csv_files_exist():
    for file in (
        config.SOURCES_CSV,
        config.QUESTIONS_CSV,
    ):
        assert file.is_file(), f"Missing file: {file}"
