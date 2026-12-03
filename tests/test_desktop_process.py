"""Real daemon process replacement, without camera consent or biometric samples."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from fatigueguard.desktop import DesktopController
from fatigueguard.paths import read_private
from fatigueguard.runtime import stop_daemon


class DesktopProcessTests(unittest.TestCase):
    def test_supervisor_replaces_a_dead_daemon_without_granting_camera(self):
        with tempfile.TemporaryDirectory() as directory:
            environment = os.environ.copy()
            environment['FATIGUEGUARD_HOME'] = directory
            process = subprocess.Popen([sys.executable, '-m', 'fatigueguard', 'daemon'],
                env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                deadline = time.monotonic() + 15
                while not (Path(directory) / 'runtime.json').exists():
                    if process.poll() is not None or time.monotonic() >= deadline:
                        self.fail('Real daemon did not publish its endpoint')
                    time.sleep(.05)
                controller = DesktopController(directory)
                controller.initialize()
                first = read_private(Path(directory) / 'runtime.json')
                process.terminate()
                process.wait(timeout=10)
                controller.refresh()
                second = read_private(Path(directory) / 'runtime.json')
                self.assertNotEqual(first['token'], second['token'])
                self.assertNotEqual(first['pid'], second['pid'])
                self.assertIsNone(controller.error)
                self.assertFalse(controller.current['monitoring'])
                self.assertFalse(controller.consent.get()['camera'])
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=10)
                try:
                    stop_daemon(directory)
                except RuntimeError:
                    pass


class DeadDaemonCleanupTests(unittest.TestCase):
    def test_shutdown_cleans_stale_publication_using_os_lock(self):
        from fatigueguard.paths import write_private
        with tempfile.TemporaryDirectory() as directory:
            write_private(Path(directory) / 'runtime.json', {'port': 1, 'token': 'x' * 43, 'pid': 0})
            result = stop_daemon(directory)
            self.assertTrue(result['stale_publication_removed'])
            self.assertFalse((Path(directory) / 'runtime.json').exists())
