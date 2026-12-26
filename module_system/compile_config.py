"""Build settings for compile.py: export folder and optional post-compile sync.

The settings live in compile_config.ini next to this file. The profile chooses
the module folder the compiler exports into; the optional sync mirrors that
whole folder to the game installation after a successful export.

Nothing in here raises on a bad config or a failed sync: compile.py reports the
problem and continues.
"""
from __future__ import absolute_import

import configparser
import os
import subprocess
from collections import namedtuple


CONFIG_FILENAME = "compile_config.ini"
PROFILES = ("main", "dev")

Settings = namedtuple("Settings", "profile export_dir sync target")


def config_path():
	return os.path.join(os.path.dirname(os.path.abspath(__file__)), CONFIG_FILENAME)


def _clean_path(value):
	"""Strip quotes and whitespace, and expand ~ and environment variables."""
	if not value:
		return ""
	value = value.strip().strip('"').strip("'").strip()
	if not value:
		return ""
	return os.path.expandvars(os.path.expanduser(value))


def _read(path):
	# interpolation=None keeps paths containing '%' intact; expandvars() handles them.
	parser = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=("#", ";"))
	parser.read(path, encoding="utf-8-sig")
	return parser


def _warning(message):
	print("WARNING (compile_config.ini): %s" % message)


def export_dir_for(profile, path=None):
	"""Return the configured export folder for one profile, or None.

	Used by tests that need the dev module folder without importing the whole
	module system.
	"""
	try:
		parser = _read(path or config_path())
		return _clean_path(parser.get(profile, "export_dir", fallback="")) or None
	except (configparser.Error, OSError, ValueError):
		return None


def configure(branch, default_export_dir, path=None, verbose=True):
	"""Resolve profile, export folder and sync settings.

	Falls back to the branch-selected folder with syncing disabled when the
	config file is missing or invalid.
	"""
	config_file = path or config_path()
	fallback_profile = "main" if branch == "main" else "dev"

	if not os.path.isfile(config_file):
		if verbose:
			print("compile_config.ini not found; using the %s branch folder and no sync." % fallback_profile)
		return Settings(fallback_profile, default_export_dir, False, "")

	try:
		parser = _read(config_file)
		profile = parser.get("compile", "profile", fallback="auto").strip().lower()
		sync = parser.getboolean("compile", "sync", fallback=False)
	except (configparser.Error, OSError, ValueError) as exc:
		_warning("could not read %s (%s). Using the %s branch folder and no sync." %
				 (config_file, exc, fallback_profile))
		return Settings(fallback_profile, default_export_dir, False, "")

	if profile == "auto":
		profile = fallback_profile
	elif profile not in PROFILES:
		_warning("unknown profile %r. Using %s." % (profile, fallback_profile))
		profile = fallback_profile

	if not parser.has_section(profile):
		_warning("section [%s] is missing. Using the %s branch folder and no sync." %
				 (profile, fallback_profile))
		return Settings(profile, default_export_dir, False, "")

	export_dir = _clean_path(parser.get(profile, "export_dir", fallback="")) or default_export_dir
	target = _clean_path(parser.get(profile, "sync_target", fallback=""))

	if sync and not target:
		_warning("[%s] sync_target is empty. Sync disabled." % profile)
		sync = False

	if verbose:
		print("Exporting to %s module folder: %s" % (profile, export_dir))
		if sync:
			print("Post-compile sync: %s -> %s" % (export_dir, target))

	return Settings(profile, export_dir, sync, target)


def sync_module(source, target):
	"""Mirror a whole module folder to the game installation with robocopy.

	Returns (True, "") on success and (False, reason) on any problem. The
	caller only prints the reason; it must not fail the compilation.
	"""
	if os.name != "nt":
		return False, "robocopy is only available on Windows"

	source = os.path.abspath(_clean_path(source))
	target = os.path.abspath(_clean_path(target))

	if os.path.normcase(source) == os.path.normcase(target):
		return False, "source and target are the same folder: %s" % source
	try:
		common = os.path.normcase(os.path.commonpath([source, target]))
		if common in (os.path.normcase(source), os.path.normcase(target)):
			return False, "source and target overlap: %s / %s" % (source, target)
	except ValueError:
		pass
	if not os.path.isdir(source):
		return False, "source folder not found: %s" % source
	if not os.path.isfile(os.path.join(source, "module.ini")):
		return False, "source is not a module folder (module.ini missing): %s" % source
	if not os.path.isdir(target):
		return False, "target folder not found: %s" % target
	if not os.path.isfile(os.path.join(target, "module.ini")):
		return False, "target is not a module folder (module.ini missing): %s" % target

	# /MIR makes the target identical to the source (including deleting files
	# that no longer exist). Quiet output: only errors reach the compiler.
	command = ["robocopy", source, target, "/MIR", "/R:1", "/W:1", "/XJ", "/MT:8",
			   "/NFL", "/NDL", "/NJH", "/NJS", "/NP"]
	try:
		result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
	except OSError as exc:
		return False, "could not run robocopy: %s" % exc

	# Robocopy exit codes 0-7 mean success, 8 and above mean at least one
	# file or directory could not be synced.
	if result.returncode >= 8:
		output = result.stdout.decode("mbcs", errors="replace") if isinstance(result.stdout, bytes) else result.stdout
		lines = [line.strip() for line in output.splitlines() if line.strip()]
		detail = " | ".join(lines[-6:]) if lines else "no robocopy output"
		return False, "robocopy exit code %d: %s" % (result.returncode, detail[:800])
	return True, ""
