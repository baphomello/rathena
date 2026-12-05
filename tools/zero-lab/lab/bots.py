"""OpenKore bots for the Zero lab, driven through files.

Each bot runs from <runtime_dir>/runs/<tag>-<who> with a copy of the account's
control folder, the labcmd plugin (cmd.txt in, lab.log out) and the
Smarter Safety Wall plugin. Monster control keeps lab bosses from making it
teleport.
tree_plugins copies plugins from the OpenKore tree (eventMacro), and files
replaces files inside the run folder ({"control/mon_control.txt": source}).
The optional visible console uses the lab's locally installed x86 console module.
plugin_repo can select a specific Smarter Safety Wall checkout for comparisons.
"""
import os, pathlib, re, shutil, subprocess, time
import config

HELPERS = pathlib.Path(__file__).parent / "openkore"
SAFETY_WALL = "smarterSafetyWall"
SAFETY_WALL_SETTINGS = f"control/{SAFETY_WALL}.txt"
NO_WINDOW = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
LAB_BOSSES = (1086, 1087, 1147, 1054, 1439, 1194)


class Bot:
    def __init__(self, who, tag, extra_cfg="", tree_plugins=(), files=None, visible=False, plugin_repo=None):
        perl, tree = config.path("perl_root"), config.path("openkore_tree")
        plugin_repo = pathlib.Path(plugin_repo) if plugin_repo else config.path("plugin_repo")
        for name in (f"{SAFETY_WALL}.pl", f"{SAFETY_WALL}.example.txt"):
            if not (plugin_repo / name).is_file():
                raise RuntimeError(f"Smarter Safety Wall checkout is missing {plugin_repo / name}")
        self.name = who
        self.root = root = config.RUNS / f"{tag}-{who}"
        if root.exists():
            shutil.rmtree(root)
        (root / "plugins").mkdir(parents=True)
        shutil.copy(HELPERS / "labcmd.pl", root / "plugins" / "labcmd.pl")
        shutil.copytree(plugin_repo, root / "plugins" / SAFETY_WALL,
                        ignore=shutil.ignore_patterns(".git"))
        for name in tree_plugins:
            shutil.copytree(tree / "plugins" / name, root / "plugins" / name)
        control = root / "control"
        shutil.copytree(config.OPENKORE / f"control-{who}", control)
        shutil.copy(tree / "control" / "timeouts.txt", control / "timeouts.txt")
        pin = config.credentials()["accounts"][who].get("pin", "")
        cfg = (control / "config.txt").read_text(encoding="utf8")
        cfg = re.sub(r"(?m)^attackAuto[ \t]+\d+$", "attackAuto 0", cfg)
        cfg += (f"\nroute_randomWalk 0\nsitAuto_idle 0\nstatsAddAuto 0\nskillsAddAuto 0\nloginPinCode {pin}\n"
                + extra_cfg.replace(";", "\n") + "\n")
        (control / "config.txt").write_text(cfg, encoding="utf8")
        (control / "sys.txt").write_text("loadPlugins 1\nlocale en\n", encoding="utf8")
        (control / "mon_control.txt").write_text("".join(f"{m} -1 0 0\n" for m in LAB_BOSSES), encoding="utf8")
        for target, source in (files or {}).items():
            destination = root / target
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(source, destination)
        env = os.environ.copy()
        env["PATH"] = os.pathsep.join([str(perl / "perl" / "bin"), str(perl / "c" / "bin"), env["PATH"]])
        env["LABCMD_DIR"] = str(root)
        env["LABCMD_ITEM_NAMES"] = str(config.ITEM_NAMES)
        perl_lib = config.RUNTIME / "dependencies" / "perl5" / "lib" / "perl5" / "MSWin32-x86-multi-thread"
        env["PERL5LIB"] = os.pathsep.join((str(HELPERS), str(perl_lib))) if visible else str(HELPERS)
        fields = config.OPENKORE / "fields"
        if not fields.is_dir():
            raise RuntimeError(f"{fields} is missing; run zero_maps.py first")
        run_tables = f"{root / 'tables'};" if (root / 'tables').is_dir() else ""
        args = [str(perl / "perl" / "bin" / "perl.exe"), "openkore.pl", f"--control={control};{tree / 'control'}",
                f"--plugins={root / 'plugins'}", f"--tables={run_tables}{config.OPENKORE / 'tables'};tables", f"--fields={fields}",
                f"--logs={root / 'logs'}", "--interface=Console" if visible else "--interface=LabNull"]
        self.out = None
        if visible:
            self.proc = subprocess.Popen(args, cwd=tree, env=env,
                                         creationflags=subprocess.CREATE_NEW_CONSOLE | subprocess.CREATE_NEW_PROCESS_GROUP)
        else:
            self.out = (root / "stdout.log").open("wb")
            self.proc = subprocess.Popen(args, cwd=tree, env=env, stdin=subprocess.DEVNULL, stdout=self.out,
                                         stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
        self.log = root / "lab.log"

    def text(self):
        return self.log.read_text("utf8", "replace") if self.log.exists() else ""

    def wait_in_game(self, seconds=180):
        end = time.time() + seconds
        while time.time() < end:
            if self.proc.poll() is not None:
                raise RuntimeError(self.name + " exited: " + self.text()[-300:])
            if "LABCMD_INGAME" in self.text():
                return
            time.sleep(0.3)
        raise RuntimeError(self.name + " not in game")

    def send(self, *lines, wait=1.5):
        command = self.root / "cmd.txt"
        while command.exists():
            if self.proc.poll() is not None:
                raise RuntimeError(self.name + " exited")
            time.sleep(0.1)
        pending = self.root / "cmd.tmp"
        pending.write_text("\n".join(lines) + "\n", encoding="utf8")
        pending.replace(command)
        time.sleep(wait)

    def grab(self, command, pattern, wait=1.5):
        mark = len(self.text())
        self.send(command, wait=wait)
        return re.findall(pattern, self.text()[mark:])

    def stop(self):
        try:
            if self.proc.poll() is None:
                self.send("quit", wait=0)
                self.proc.wait(timeout=20)
        except Exception:
            pass
        if self.proc.poll() is None:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.proc.pid)], capture_output=True,
                           creationflags=NO_WINDOW)
        if self.out:
            self.out.close()

    def warnings(self):
        source = self.root / ("stdout.log" if self.out else "lab.log")
        output = source.read_bytes().decode("utf8", "replace") if source.exists() else ""
        return [line for line in output.splitlines()
                if re.search(r"uninitialized|isn.t numeric|Can.t locate|syntax error| at \S+ line \d+", line)
                and "Wide character" not in line]


STATE = r"""eval Log::message(sprintf("STATE job=%s lv=%d/%d map=%s pos=%d,%d hp=%d/%d sp=%d/%d skills=%d\n", $char->{jobID}, $char->{lv}, $char->{lv_job}, $field->baseName, $char->{pos_to}{x}, $char->{pos_to}{y}, $char->{hp}, $char->{hp_max}, $char->{sp}, $char->{sp_max}, scalar grep { $char->{skills}{$_}{lv} } keys %{$char->{skills} || {}}))"""
MONS = r"""eval Log::message("MONS " . join(';', map { "$_->{nameID}:$_->{name}:$_->{pos_to}{x},$_->{pos_to}{y}" } @{$monstersList->getItems}) . "\n")"""
SKILL = r"""eval Log::message(sprintf("SKILL %s=%d\n", $_, $char->getSkillLevel(Skill->new(handle => $_)))) for qw(MG_SAFETYWALL MG_ENERGYCOAT WZ_METEOR WZ_QUAGMIRE WZ_ICEWALL AL_HEAL)"""
INV = r"""eval my $g = $char->inventory->getByNameID(717); Log::message("BLUEGEM " . ($g ? $g->{amount} : 0) . "\n")"""
