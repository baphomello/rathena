"""Create ZeroGM and ZeroWizard and the OpenKore tables/control for the lab.

Characters are inserted while offline; body is set to the class because
rAthena keeps body 0 (Novice) for SQL-created characters and the client
draws the body sprite from it. Existing characters are left untouched.
"""
import re
import config, zerolab

CHARACTERS = {
    "gm": dict(name="ZeroGM", cls=0, base=80, job=10, stats=(50, 50, 50, 50, 50, 50), map=("prontera", 156, 191)),
    "wizard": dict(name="ZeroWizard", cls=9, base=80, job=50, stats=(1, 30, 30, 90, 70, 1), map=("prontera", 150, 191)),
}
PACKET_VERSION = "kRO/Ragexe_2021_11_03"
EXTRA_RECV_PACKETS = ["02F7 47"]


def create_characters(db, accounts):
    for key, c in CHARACTERS.items():
        account_id = db.run(database=zerolab.DB_NAME,
                            sql=f"SELECT account_id FROM login WHERE userid={zerolab.sql_text(accounts[key]['userid'])}").strip()
        if db.run(database=zerolab.DB_NAME, sql=f"SELECT COUNT(*) FROM `char` WHERE account_id={account_id}").strip() != "0":
            print(key, "already has a character")
            continue
        s, (map_name, x, y) = c["stats"], c["map"]
        db.run(database=zerolab.DB_NAME, sql=(
            "INSERT INTO `char` (account_id, char_num, name, class, body, base_level, job_level, str, agi, vit, `int`, dex, luk, "
            "max_hp, hp, max_sp, sp, last_map, last_x, last_y, save_map, save_x, save_y, sex) VALUES "
            f"({account_id}, 0, {zerolab.sql_text(c['name'])}, {c['cls']}, {c['cls']}, {c['base']}, {c['job']}, "
            f"{s[0]}, {s[1]}, {s[2]}, {s[3]}, {s[4]}, {s[5]}, 3000, 3000, 1500, 1500, "
            f"'{map_name}', {x}, {y}, '{map_name}', {x}, {y}, 'M')"))
        print(key, "character created:", c["name"])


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
    accounts = config.credentials()["accounts"]
    create_characters(config.database(), accounts)
    write_openkore_files(accounts)


if __name__ == "__main__":
    main()
