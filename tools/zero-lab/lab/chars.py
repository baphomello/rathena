"""Create ZeroGM and ZeroWizard and the OpenKore tables/control for the lab, or
give an offline ZeroWizard a fresh build (--fresh-wizard BASE JOB).

Characters are written while offline; body is set to the class because
rAthena keeps body 0 (Novice) for SQL-created characters and the client
draws the body sprite from it. A fresh build sets every stat to 1 with the
status points of the base level, and removes every skill except Basic Skill 9
and Energy Coat (a quest skill in Zero) with the skill points of a Mage at job
50 plus the Wizard's job level.
"""
import re, sys
import config, zerolab

CHARACTERS = {
    "gm": dict(name="ZeroGM", cls=0, base=80, job=10, stats=(50, 50, 50, 50, 50, 50), map=("prontera", 156, 191)),
    "wizard": dict(name="ZeroWizard", cls=9, base=70, job=70, stats=(1, 1, 1, 1, 1, 1), map=("prontera", 150, 191)),
}
PACKET_VERSION = "kRO/Ragexe_2021_11_03"
EXTRA_RECV_PACKETS = ["02F7 47"]
NV_BASIC, MG_ENERGYCOAT = 1, 157
FIRST_CLASS_SKILL_POINTS = 49


def status_points(base_level):
    table = (zerolab.REPO / "db" / "re" / "statpoint.yml").read_text(encoding="utf-8")
    points = dict(re.findall(r"- Level: (\d+)\n\s+Points: (\d+)", table))
    return int(points[str(base_level)])


def sql(db, statement):
    return db.run(database=zerolab.DB_NAME, sql=statement).strip()


def fresh_wizard(db, base_level, job_level):
    name = zerolab.sql_text(CHARACTERS["wizard"]["name"])
    row = sql(db, f"SELECT char_id, online FROM `char` WHERE name={name}").split("\t")
    if len(row) != 2 or row[1] != "0":
        sys.exit("ZeroWizard must exist and be offline")
    char_id = row[0]
    skill_points = FIRST_CLASS_SKILL_POINTS + job_level - 1
    sql(db, f"UPDATE `char` SET base_level={base_level}, base_exp=0, job_level={job_level}, job_exp=0, "
            "str=1, agi=1, vit=1, `int`=1, dex=1, luk=1, "
            f"status_point={status_points(base_level)}, skill_point={skill_points}, hp=999999, sp=999999 "
            f"WHERE char_id={char_id}")
    sql(db, f"DELETE FROM skill WHERE char_id={char_id} AND id NOT IN ({NV_BASIC}, {MG_ENERGYCOAT})")
    sql(db, f"INSERT INTO skill (char_id, id, lv, flag) VALUES ({char_id}, {NV_BASIC}, 9, 0) "
            "ON DUPLICATE KEY UPDATE lv=9")
    print(f"ZeroWizard: {base_level}/{job_level}, stats 1, {status_points(base_level)} status points, "
          f"{skill_points} skill points")


def create_characters(db, accounts):
    for key, c in CHARACTERS.items():
        account_id = sql(db, f"SELECT account_id FROM login WHERE userid={zerolab.sql_text(accounts[key]['userid'])}")
        if sql(db, f"SELECT COUNT(*) FROM `char` WHERE account_id={account_id}") != "0":
            print(key, "already has a character")
            continue
        s, (map_name, x, y) = c["stats"], c["map"]
        sql(db, "INSERT INTO `char` (account_id, char_num, name, class, body, base_level, job_level, str, agi, vit, "
                "`int`, dex, luk, max_hp, hp, max_sp, sp, last_map, last_x, last_y, save_map, save_x, save_y, sex) "
                f"VALUES ({account_id}, 0, {zerolab.sql_text(c['name'])}, {c['cls']}, {c['cls']}, {c['base']}, "
                f"{c['job']}, {s[0]}, {s[1]}, {s[2]}, {s[3]}, {s[4]}, {s[5]}, 3000, 3000, 1500, 1500, "
                f"'{map_name}', {x}, {y}, '{map_name}', {x}, {y}, 'M')")
        print(key, "character created:", c["name"])
        if key == "wizard":
            fresh_wizard(db, c["base"], c["job"])


def write_openkore_files(accounts):
    tables = config.OPENKORE / "tables"
    (tables / PACKET_VERSION).mkdir(parents=True, exist_ok=True)
    (tables / "servers.txt").write_text(
        f"[Zero Lab]\nip 127.0.0.1\nport {zerolab.PORTS['login']}\nprivate 1\nmaster_version 1\nversion 55\n"
        f"serverType kRO_RagexeRE_2021_11_03\nserverEncoding Western\naddTableFolders {PACKET_VERSION};kRO\n"
        "charBlockSize 175\n", encoding="utf-8")
    recv = (config.path("openkore_tree") / "tables" / PACKET_VERSION / "recvpackets.txt").read_text(encoding="utf-8")
    (tables / PACKET_VERSION / "recvpackets.txt").write_text(
        recv.rstrip("\r\n") + "\n" + "\n".join(EXTRA_RECV_PACKETS) + "\n", encoding="utf-8")
    template = config.path("openkore_control_template").read_text(encoding="utf-8")
    for key in CHARACTERS:
        control = config.OPENKORE / f"control-{key}"
        control.mkdir(parents=True, exist_ok=True)
        if (control / "config.txt").exists():
            continue
        cfg = re.sub(r"(?m)^master[ \t].*$", "master Zero Lab", template)
        cfg = re.sub(r"(?m)^username[ \t].*$", "username " + accounts[key]["userid"], cfg)
        cfg = re.sub(r"(?m)^password[ \t].*$", "password " + accounts[key]["password"], cfg)
        cfg = re.sub(r"(?m)^lockMap[ \t].*$", "lockMap", cfg)
        cfg = re.sub(r"(?m)^char[ \t].*$", "char 0", cfg)
        (control / "config.txt").write_text(cfg, encoding="utf-8")
        print("control written:", control.name)


def main():
    if sys.argv[1:2] == ["--fresh-wizard"]:
        fresh_wizard(config.database(), int(sys.argv[2]), int(sys.argv[3]))
        return
    accounts = config.credentials()["accounts"]
    create_characters(config.database(), accounts)
    write_openkore_files(accounts)


if __name__ == "__main__":
    main()
