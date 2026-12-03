import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, call, patch

from cogs.Updater.module import (
    UpdateError,
    UpdateResult,
    Updater,
    _create_backup,
    _stash_local_changes,
    _validate_git_repository,
)


class CreateBackupTests(unittest.TestCase):
    def test_backup_contains_existing_data_and_keeps_only_ten_archives(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            repository = Path(temporary_directory)
            files = {
                Path(".env"): "TOKEN=test-token",
                Path("config/config.yml"): "setting: test",
                Path("cogs/KP/database.json"): "{}",
                Path("cogs/NewTickets/database.json"): "{}",
            }
            for relative_path, contents in files.items():
                file_path = repository / relative_path
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_text(contents, encoding="utf-8")

            backup_directory = repository / "backups"
            backup_directory.mkdir()
            old_backups = [
                backup_directory / f"bot-backup-20200101-000000-{index:06}.zip"
                for index in range(10)
            ]
            for old_backup in old_backups:
                old_backup.touch()

            backup = _create_backup(repository)

            with zipfile.ZipFile(backup) as archive:
                self.assertEqual(
                    set(archive.namelist()),
                    {path.as_posix() for path in files},
                )
                self.assertEqual(archive.read(".env"), b"TOKEN=test-token")

            remaining_backups = list(backup_directory.glob("bot-backup-*.zip"))
            self.assertEqual(len(remaining_backups), 10)
            self.assertNotIn(old_backups[0], remaining_backups)


class ValidateGitRepositoryTests(unittest.TestCase):
    def test_missing_dot_git_directory_is_reported_before_update(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            repository = Path(temporary_directory)

            with self.assertRaises(UpdateError) as context:
                _validate_git_repository("git", repository)

            self.assertIn("brak katalogu .git", str(context.exception))


class StashLocalChangesTests(unittest.TestCase):
    @patch("cogs.Updater.module._run_git")
    def test_stashes_tracked_changes_before_update(self, run_git):
        run_git.return_value = " M cogs/Updater/module.py"

        with tempfile.TemporaryDirectory() as temporary_directory:
            stashed = _stash_local_changes("git", Path(temporary_directory))

        self.assertTrue(stashed)
        self.assertEqual(
            run_git.call_args_list[0],
            call(
                "git",
                Path(temporary_directory),
                "status",
                "--porcelain",
                "--untracked-files=no",
            ),
        )
        self.assertEqual(run_git.call_args[0][2:6], ("stash", "push", "--quiet", "-m"))

    @patch("cogs.Updater.module._run_git")
    def test_does_not_create_stash_when_worktree_is_clean(self, run_git):
        run_git.return_value = ""

        with tempfile.TemporaryDirectory() as temporary_directory:
            stashed = _stash_local_changes("git", Path(temporary_directory))

        self.assertFalse(stashed)
        run_git.assert_called_once_with(
            "git",
            Path(temporary_directory),
            "status",
            "--porcelain",
            "--untracked-files=no",
        )


class UpdateCommandTests(unittest.IsolatedAsyncioTestCase):
    async def test_defers_interaction_before_checking_owner(self):
        events = []
        bot = SimpleNamespace(
            is_owner=AsyncMock(side_effect=lambda user: events.append("owner") or True)
        )
        interaction = SimpleNamespace(
            user=object(),
            response=SimpleNamespace(
                defer=AsyncMock(side_effect=lambda **kwargs: events.append("defer"))
            ),
            followup=SimpleNamespace(send=AsyncMock()),
        )
        updater = Updater(bot)
        result = UpdateResult("backup.zip", "commit", False, False)

        with patch(
            "cogs.Updater.module.asyncio.to_thread",
            new=AsyncMock(return_value=result),
        ):
            await Updater.update_bot.callback(updater, interaction)

        self.assertEqual(events[:2], ["defer", "owner"])
        interaction.response.defer.assert_awaited_once_with(
            ephemeral=True,
            thinking=True,
        )


if __name__ == "__main__":
    unittest.main()
