"""The edited t3os files parse, and nothing publishes a screen. Needs the network once."""
import importlib.machinery, importlib.util, pathlib, re, subprocess, tempfile, unittest

here = pathlib.Path(__file__).resolve().parent.parent
loader = importlib.machinery.SourceFileLoader("adopt", str(here / "t3os-adopt"))
adopt = importlib.util.module_from_spec(importlib.util.spec_from_loader("adopt", loader))
import sys; sys.dont_write_bytecode = True
loader.exec_module(adopt)


class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        source = adopt.release(pathlib.Path(cls.tmp.name))
        cls.few = {u: adopt.files(source, u, "~/Code", {"tools", "updates"}) for u in ("24.04", "26.04")}
        cls.all = {u: adopt.files(source, u, "~/Code", set(adopt.CHOICES), "- A fact.") for u in ("24.04", "26.04")}
        cls.sets = {**{f"{u} few": w for u, w in cls.few.items()}, **{f"{u} all": w for u, w in cls.all.items()}}

    def test_scripts_parse(self):
        for wanted in self.sets.values():
            for path, (data, mode) in wanted.items():
                shell = data.split(b"\n")[0]
                if b"python" in shell or path.endswith(".py"):
                    compile(data, path, "exec")
                elif re.match(rb"#!.*sh\b", data) or path.endswith(".sh"):
                    done = subprocess.run(["bash" if b"bash" in shell else "sh", "-n"], input=data, capture_output=True)
                    self.assertEqual(done.returncode, 0, (path, done.stderr))

    def test_screens_stay_private(self):
        for name, wanted in self.sets.items():
            self.assertIn(b"-localhost", wanted["/etc/systemd/user/t3os-display.service"][0])
            space = importlib.util.module_from_spec(importlib.util.spec_from_loader("space", None))
            exec(compile(wanted["/usr/local/bin/t3os-space"][0], "t3os-space", "exec"), space.__dict__)
            calls = []
            space.tailscale_serve = lambda *args: calls.append(args) or '{"TCP": {}}'
            spaces = space.Spaces()
            spaces.shared.add(1)
            spaces.share()
            self.assertEqual(bool(calls), name.endswith("all"), name)

    def test_nothing_that_can_erase_or_cut_off(self):
        for wanted in self.sets.values():
            for word in ("netplan", "sshd", "firstboot", "storage", "preferences.d", "sources.list", "net-watchdog", "gai.conf"):
                self.assertFalse([p for p in wanted if word in p], word)
        for wanted in self.few.values():
            for word in ("sudoers", "watchdog", "system.conf.d", "sleep.conf", "firewall", "cpu-performance", "NetworkManager"):
                self.assertFalse([p for p in wanted if word in p], word)
            self.assertNotIn(b"panic_on_oops", wanted["/etc/sysctl.d/90-t3os.conf"][0])

    def test_notes_and_update_go_through_this_tool(self):
        self.assertTrue(self.all["24.04"]["/etc/t3os/AGENTS.md"][0].endswith(b"\n- A fact.\n"))
        with tempfile.TemporaryDirectory() as folder:
            command = pathlib.Path(folder, "t3os")
            history = pathlib.Path(folder, "history.jsonl")  # of an old install, whatever this machine runs
            history.write_text('{"kind": "install", "version": "0.0.4", "stage": "alpha", "commit": "dcbf156"}\n')
            code = self.few["24.04"]["/usr/local/bin/t3os"][0]
            self.assertEqual(code.count(b"/var/lib/t3os/history.jsonl"), 1)
            command.write_bytes(code.replace(b"/var/lib/t3os/history.jsonl", str(history).encode()))
            shown = subprocess.run([sys.executable, str(command), "update"], capture_output=True, text=True).stdout
        self.assertIn("t3os-adopt apply", shown)
        self.assertNotIn("git diff", shown)

    def test_chrome_wrapper_leaves_the_desktop_alone(self):
        script = self.few["24.04"]["/usr/local/bin/google-chrome"][0].decode().replace("exec /usr/bin/google-chrome-stable", "echo")
        for display, there in ((":0", False), (":1", False), (":99", True), (":101", True)):
            shown = subprocess.run(["sh", "-c", script, "sh", "https://t3os.dev"], capture_output=True, text=True,
                                   env={"DISPLAY": display, "HOME": "/nowhere", "PATH": "/usr/bin:/bin"}).stdout
            self.assertEqual("--start-maximized" in shown, there, display)

    def test_only_the_owner_can_use_a_screen(self):
        for wanted in self.sets.values():
            self.assertIn(b'"-local:"', wanted["/usr/local/bin/t3os-space"][0])
            self.assertIn(b"xhost -local:", wanted["/etc/systemd/user/t3os-wm.service"][0])

    def test_higher_limits_stay(self):
        old, adopt.out = adopt.out, lambda *_: "2000000"
        self.addCleanup(setattr, adopt, "out", old)
        lines = {m[1]: adopt.keep_higher(m) for m in adopt.re.finditer(r"^([\w.]+) = (\d+)\n", "fs.a = 5\nkernel.panic = 10\n", adopt.re.M)}
        self.assertEqual(lines, {"fs.a": "", "kernel.panic": "kernel.panic = 10\n"})

    def test_hook_moves_apps_off_the_desktop(self):
        hook = self.few["24.04"]["/usr/local/lib/t3os/agent-shell.sh"][0].decode()
        with tempfile.TemporaryDirectory() as folder:
            hook = hook.replace("/tmp/t3os-spaces/by-key", folder).replace("/tmp/t3os-spaces", folder).replace("-S /tmp/.X11-unix/X${_t3os_display#:}", "1 == 1")
            pathlib.Path(folder, "mine").write_text(":101\n")
            for key, before, after in (("mine", ":0", ":101"), ("mine", "", ":101"), ("mine", ":0.0", ":101"),
                                       ("mine", "host:10.0", "host:10.0"), ("other", ":0", ":0")):
                done = subprocess.run(["bash", "-c", hook + "\necho $DISPLAY"], capture_output=True, text=True,
                                      env={"T3OS_AGENT": "claude", "CLAUDE_CODE_SESSION_ID": key, "DISPLAY": before, "PATH": "/usr/bin:/bin"})
                self.assertEqual(done.stdout.strip(), after, (key, before, done.stderr))

    def test_codex_block_round_trip(self):
        old = "model = 'x'\n"
        self.assertEqual(adopt.codex_block(old).replace(adopt.codex_block(""), "").rstrip("\n") + "\n", old)


if __name__ == "__main__":
    unittest.main()
