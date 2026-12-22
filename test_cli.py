import os
from pathlib import Path
import subprocess as sp
import signal
import sys
from tempfile import TemporaryDirectory
import unittest

tool = str(Path(__file__).resolve().with_name("agenttraffic"))


class Traffic(unittest.TestCase):
    def test_pipeline(self):
        with TemporaryDirectory() as d:
            result = sp.run([tool, "run", "--resource", "pipe", "--", "sh", "-c", "kill -PIPE $$"],
                            env=dict(os.environ, XDG_CACHE_HOME=d), capture_output=True, timeout=5)
            self.assertEqual(result.returncode, -signal.SIGPIPE)

    def test_repository_overrides(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            outer = root / "outer"
            env = dict(os.environ, XDG_CACHE_HOME=str(root / "cache"), GIT_CONFIG_GLOBAL=os.devnull)
            names = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR")
            for name in names:
                env.pop(name, None)
            for checkout in (outer, outer / "other"):
                sp.run(["git","init","-q",checkout],check=True,env=env)
            git_dir = str(outer / ".git")
            def check(code, overrides, *args):
                got = sp.run([tool,*args],env=env | overrides,cwd=outer,capture_output=True,timeout=6)
                self.assertEqual(got.returncode,code,got.stderr)
                return got
            outer_env = {"GIT_DIR": git_dir, "GIT_WORK_TREE": str(outer)}
            for overrides, args in [
                (outer_env, ["check", "--path", "other/file"]),
                ({"GIT_DIR": ""}, ["check"]),
                ({"GIT_COMMON_DIR": git_dir}, ["check", "--resource", "stage", "--path", "file"]),
                ({"GIT_WORK_TREE": str(outer)}, ["run", "--", "echo", "started"]),
            ]:
                got = check(2, overrides, *args)
                self.assertEqual(got.stdout, b"")
                self.assertIn(("unset " + ", ".join(overrides)).encode(), got.stderr)
                self.assertNotIn(os.fsencode(d), got.stderr)
            self.assertFalse((root / "cache").exists())
            check(0, outer_env, "check", "--resource", "stage")
            check(75, outer_env, "run", "--resource", "stage", "--",
                  tool, "check", "--resource", "stage")

    def test_worktree_conflicts(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            checkout = root / "one"
            second = root / "two"
            env = dict(os.environ, XDG_CACHE_HOME=str(root / "cache"), GIT_CONFIG_GLOBAL=os.devnull)
            sp.run(["git","init","-q",checkout],check=True,env=env)
            sp.run(["git","-c","user.name=Tester","-c","user.email=dev@example.org",
                    "commit","-q","--allow-empty","-m","test"],check=True,cwd=checkout,env=env)
            sp.run(["git","worktree","add","-q","--detach",second],cwd=checkout,env=env,check=True)
            def check(code,*args):
                got = sp.run([tool,*args],env=env,cwd=second,capture_output=True,timeout=6)
                self.assertEqual(got.returncode,code,got.stderr)
                return got.stderr
            cmd = [tool,"run","--path","ui","--resource","stage","--",sys.executable,
                   "-c","print('ready',flush=True);input()"]
            with sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,env=env,cwd=checkout) as holder:
                try:
                    self.assertEqual(holder.stdout.readline(),b"ready\n")
                    check(75,"check","--path","ui/menu.py")
                    check(75,"check")
                    check(75,"check","--resource","stage","--wait","0.1")
                    check(0,"check","--path","ui2")
                    check(0,"check","--resource","other")
                    self.assertEqual(check(75,"check","--path","other","--resource","stage"), b"busy\n")
                    self.assertEqual(
                        check(75,"check","--verbose","--path","other","--path","ui/menu.py"),
                        b"busy\nconflict: path 'ui' is reserved\n")
                    self.assertEqual(check(75,"check","--verbose"),
                                     b"busy\nconflict: path '.' or a path below it is reserved\n")
                    self.assertEqual(
                        check(75,"run","--verbose","--wait","0.1","--path","other","--resource","stage",
                              "--","echo","private-argument"),
                        b"busy\nconflict: resource 'stage' is reserved\n")
                    self.assertEqual(check(0,"check","--verbose","--path","other"), b"")
                    locks = root / "cache" / "agenttraffic-locks"
                    self.assertTrue(all(f.stat().st_size == 0 for f in locks.iterdir()))
                    check(0,"check","--path","other")
                    check(2,"check","--path","../outside")
                    with sp.Popen([tool, "check", "--resource", "stage", "--wait", "4"],
                                  cwd=second, env=env, stdout=sp.PIPE) as waiter:
                        with self.assertRaises(sp.TimeoutExpired):
                            waiter.wait(timeout=0.25)
                        holder.communicate(b"done\n", timeout=5)
                        self.assertEqual(waiter.wait(timeout=5), 0)
                finally:
                    if holder.poll() is None:
                        holder.communicate(b"done\n",timeout=5)
            check(0,"check","--path","ui/menu.py")
            check(0,"check","--resource","stage")
            check(2, "check", "--path", "")
            check(127, "run", "--", "./missing")
            check(126, "run", "--", ".")
            sp.run(["git","worktree","add","-q","--detach","nested"],cwd=second,env=env,check=True)
            check(2, "check", "--path", "nested/ui/file")
            check(23,"run","--",sys.executable,"-c","import sys;sys.exit(23)")
