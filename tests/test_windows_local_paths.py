"""Windows path parsing/denial before any network file operation."""
import os
from pathlib import Path
import unittest
from fatigueguard.paths import private_dir, read_private


@unittest.skipUnless(os.name=='nt','Actual Windows UNC path semantics required')
class WindowsLocalPathTests(unittest.TestCase):
    def test_unc_is_rejected_before_directory_or_secret_read(self):
        for text in (r'\\example.invalid\share\fatigueguard',r'\\?\UNC\example.invalid\share\fatigueguard'):
            for operation in (private_dir,read_private):
                with self.subTest(path=text,operation=operation.__name__):
                    with self.assertRaisesRegex(PermissionError,'local Windows drive'):
                        operation(Path(text))


if __name__=='__main__': unittest.main()
