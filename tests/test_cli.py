import hashlib
import os
import subprocess
import sys
import unittest

from k8s_error_goroutine_check import cli


class Capture:
    def __init__(self):
        self.value = ''

    def write(self, value):
        self.value += value


class CommandTests(unittest.TestCase):
    def run_main(self, argv, reader=None):
        out, err = Capture(), Capture()
        old_out, old_err = sys.stdout, sys.stderr
        try:
            sys.stdout, sys.stderr = out, err
            status = cli.main(argv, reader)
        finally:
            sys.stdout, sys.stderr = old_out, old_err
        return status, out.value.encode(), err.value.encode()

    def check_body(self, body, expected):
        self.assertEqual(self.run_main(['file'], lambda path: body), expected)

    def check_args(self, argv, expected):
        def refuse(path):
            self.fail('reader called')
        self.assertEqual(self.run_main(argv, refuse), expected)

    def run_module(self, module, argument, expected):
        result = subprocess.run([sys.executable, '-B', '-m', module, argument], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual((result.returncode, result.stdout, result.stderr), expected)

    def test_missing_path(self):
        self.assertEqual(self.run_main(['samples/no-such-file']), (1, b'', b'unreadable\n'))

    def test_directory(self):
        self.assertEqual(self.run_main(['tests']), (1, b'', b'unreadable\n'))

    def test_oserror(self):
        def fail(path):
            raise OSError('read failed')
        self.assertEqual(self.run_main(['file'], fail), (1, b'', b'unreadable\n'))

    def test_sample_bytes(self):
        fixtures = {'empty.txt': (0, 'd41d8cd98f00b204e9800998ecf8427e'), 'one.txt': (2, 'b026324c6904b2a9cb4b88d6d61c81d1'), 'two.txt': (6, '0059f5a7db8142d9fdc64749959563bf'), 'three.txt': (18, '574a68c869125352d080f1d7754a2c5e'), 'skip.txt': (11, 'bc1ff9d5b12b67c0ca0e8aeb674fd66b'), 'bad-line.txt': (4, '2bb6aed5111ef9726bcf6eef982ff32b')}
        for name, expected in fixtures.items():
            with open(os.path.join('samples', name), 'rb') as source:
                data = source.read()
            self.assertEqual((len(data), hashlib.md5(data).hexdigest()), expected)
        self.check_body(b'', (0, b'nil\n', b''))

    def test_streams(self):
        for body, expected in [(b'a', (0, b'a\n', b'')), (b'*', (1, b'', b'bad-line\n')), (b'a' * 65537, (2, b'', b'too-large\n'))]:
            self.check_body(body, expected)

    def test_help_bytes(self):
        data = cli.HELP.encode()
        self.assertEqual((len(data), hashlib.md5(data).hexdigest()), (240, '16df6a3d3bb19a13c252b0f0ee405da0'))
        self.check_args(['--help'], (0, data, b''))


OK_NIL = (0, b'nil\n', b'')
BAD = (1, b'', b'bad-line\n')
ENC = (1, b'', b'bad-encoding\n')
MANY = (1, b'', b'too-many\n')
LARGE = (2, b'', b'too-large\n')
USAGE = (2, b'', b'usage\n')


def success(text):
    return (0, text, b'')


bodies = {
    'empty_file': (b'', OK_NIL), 'one_nil': (b'nil\n', OK_NIL), 'two_nils': (b'nil\nnil\n', OK_NIL),
    'one_message': (b'1\n', success(b'1\n')), 'skip_nil': (b'1\nnil\n', success(b'1\n')),
    'two_messages': (b'1\n267\n', success(b'1\n267\n')), 'three_messages': (b'nil\n1\nnil\n1234\n22\n', success(b'1\n1234\n22\n')),
    'middle_row': (b'1\nnil\n1234\n', success(b'1\n1234\n')), 'reverse_pair': (b'267\n1\n', success(b'1\n267\n')),
    'byte_order_case': (b'a\nB\n', success(b'B\na\n')), 'digit_before_letter': (b'A\n9\n', success(b'9\nA\n')),
    'one_letter': (b'a\n', success(b'a\n')), 'message_64': (b'a' * 64, success(b'a' * 64 + b'\n')),
    'keeps_case': (b'Abc\n', success(b'Abc\n')), 'digit_in_message': (b'a1\n', success(b'a1\n')),
    'true': (b'true\n', success(b'true\n')), 'false': (b'false\n', success(b'false\n')), 'none': (b'none\n', success(b'none\n')),
    'nil_upper': (b'NIL\n', success(b'NIL\n')), 'nil_mixed': (b'Nil\n', success(b'Nil\n')), 'nils_word': (b'nils\n', success(b'nils\n')),
    'no_final_lf': (b'1', success(b'1\n')), 'nil_no_lf': (b'nil', OK_NIL), 'crlf': (b'1\r\n', success(b'1\n')),
    'nil_crlf': (b'nil\r\n', OK_NIL), 'two_no_final_lf': (b'1\n267', success(b'1\n267\n')),
    '256_nils': (b'nil\n' * 256, OK_NIL), '256_messages': (b'a\n' * 256, success(b'a\n' * 256)),
    'only_lf': (b'\n', BAD), 'two_lfs': (b'\n\n', BAD), 'only_crlf': (b'\r\n', BAD), 'three_spaces': (b'   ', BAD),
    'one_space': (b' ', BAD), 'tab': (b'a\tb', BAD), 'vertical_tab': (b'a\x0bb', BAD), 'form_feed': (b'a\x0cb', BAD),
    'lone_cr': (b'1\r', BAD), 'two_cr_lf': (b'1\r\r\n', BAD), 'nil_space': (b'nil ', BAD), 'space_nil': (b' nil', BAD),
    'blank_between': (b'1\n\n2', BAD), 'hyphen': (b'a-b', BAD), 'underscore': (b'a_b', BAD), 'star': (b'a*b', BAD),
    'quote': (b'a"b', BAD), 'backslash': (b'a\\b', BAD), 'paren': (b'a(b', BAD), 'eacute': (b'\xc3\xa9', BAD),
    'fullwidth_digit': (b'\xef\xbc\x91', BAD), 'message_65': (b'a' * 65, BAD), 'bom': (b'\xef\xbb\xbf1', BAD),
    'repeat_kept': (b'abc\nabc\n', success(b'abc\nabc\n')), 'repeat_sorted': (b'b\na\na\n', success(b'a\na\nb\n')),
    'nil_then_bad': (b'nil\n***\n', BAD), 'bad_then_repeat': (b'***\nabc\nabc\n', BAD),
    '257_nils': (b'nil\n' * 257, MANY), '257_stars': (b'***\n' * 257, MANY), '256_stars': (b'***\n' * 256, BAD),
    '255_then_bad': (b'a\n' * 255 + b'***\n', BAD), '256_then_bad': (b'a\n' * 256 + b'***\n', MANY),
    'byte_255': (b'\xff', ENC), 'byte_128': (b'\x80', ENC), 'nul': (b'\0', ENC), '65536': (b'a' * 65536, BAD),
    '65537': (b'a' * 65537, LARGE), '65537_nul': (b'\0' + b'a' * 65536, LARGE), '65537_ff': (b'\xff' + b'a' * 65536, LARGE),
    'encoding_before_line_cap': (b'\x80\n' * 257, ENC),
}


def body_test(body, expected):
    def test(self):
        self.check_body(body, expected)
    return test


for name, (body, expected) in bodies.items():
    setattr(CommandTests, 'test_' + name, body_test(body, expected))

args = {'no_args': [], 'two_paths': ['a', 'b'], 'version_flag': ['--version'], 'double_dash': ['--'],
        'unknown_flag': ['--bogus'], 'help_and_flag': ['-h', '--help'], 'help_assign': ['--help=yes'],
        'jammed_help': ['-help'], 'newline_arg': ['a\nb'], 'cr_arg': ['a\rb'], 'sole_dash': ['-'], 'dash_name': ['-file'],
        'short_help': ['-h'], 'long_help': ['--help']}


def arg_test(argv):
    def test(self):
        expected = (0, cli.HELP.encode(), b'') if argv in (['-h'], ['--help']) else USAGE
        self.check_args(argv, expected)
    return test


for name, argv in args.items():
    setattr(CommandTests, 'test_' + name, arg_test(argv))

modules = {
    'package_usage': ('k8s_error_goroutine_check', '--bogus', USAGE), 'cli_usage': ('k8s_error_goroutine_check.cli', '--bogus', USAGE),
    'package_three': ('k8s_error_goroutine_check', 'samples/three.txt', success(b'1\n1234\n22\n')),
    'cli_two': ('k8s_error_goroutine_check.cli', 'samples/two.txt', success(b'1\n267\n')),
    'package_one': ('k8s_error_goroutine_check', 'samples/one.txt', success(b'1\n')),
    'package_empty': ('k8s_error_goroutine_check', 'samples/empty.txt', OK_NIL),
    'package_skip': ('k8s_error_goroutine_check', 'samples/skip.txt', success(b'1\n1234\n')),
    'package_bad': ('k8s_error_goroutine_check', 'samples/bad-line.txt', BAD),
}


def module_test(module, argument, expected):
    def test(self):
        self.run_module(module, argument, expected)
    return test


for name, values in modules.items():
    setattr(CommandTests, 'test_' + name, module_test(*values))
