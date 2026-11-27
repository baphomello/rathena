"""Give an offline ZeroWizard a moderate Zero Global equipment set.

The set follows a typical Zero Wizard (Black Witch Hat, Witch's Broom, Nordium
Plate, Hill Patrol Boots...) at lower refines, with a few random options
(affixes) inside Zero Global's ranges and a Vitata Card. Items from an earlier
run of this script are replaced, and everything is equipped in its own slot.
"""
import sys
import config, zerolab

FLEE, MATK, MATK_PERCENT, MAX_HP, BOSS_MAGIC_DAMAGE, VARIABLE_CAST = 22, 19, 14, 1, 152, 170
VITATA_CARD = 4053

# (item, equip location bit, refine, card, [(random option, value)])
GEAR = [
    (19358, 0x0100, 7, 0, [(FLEE, 8)]),                                  # Black Witch Hat
    (19333, 0x0200, 0, 0, [(MATK, 10)]),                                 # Clock Tower Manager Headphones
    (19238, 0x0001, 0, 0, []),                                           # Poring Village Leek
    (26140, 0x0002, 7, 0, [(MATK_PERCENT, 3), (BOSS_MAGIC_DAMAGE, 4)]),  # Witch's Broom
    (460070, 0x0020, 5, 0, []),                                          # Silver Guard
    (450586, 0x0010, 7, 0, [(FLEE, 8), (MAX_HP, 200)]),                  # Nordium Plate
    (20867, 0x0004, 5, 0, [(VARIABLE_CAST, 5), (FLEE, 7)]),              # Subjugation Team's Shoulder Belt
    (470466, 0x0040, 7, 0, [(FLEE, 8)]),                                 # Hill Patrol Boots
    (28569, 0x0008, 4, VITATA_CARD, []),                                 # Shimmering Opal Earrings (right only)
    (28541, 0x0080, 0, 0, []),                                           # Expedition Magic Ring
]
ITEM_IDS = [item for item, *_ in GEAR] + [VITATA_CARD]


def give(db):
    name = zerolab.sql_text("ZeroWizard")
    row = db.run(database=zerolab.DB_NAME, sql=f"SELECT char_id, online FROM `char` WHERE name={name}").split()
    if len(row) != 2 or row[1] != "0":
        sys.exit("ZeroWizard must exist and be offline")
    char_id = row[0]
    items = ", ".join(str(item) for item, *_ in GEAR)
    statements = [f"UPDATE inventory SET equip=0 WHERE char_id={char_id}",
                  f"DELETE FROM inventory WHERE char_id={char_id} AND nameid IN ({items})"]
    for item, location, refine, card, options in GEAR:
        padded = (options + [(0, 0)] * 5)[:5]
        columns = ", ".join(f"option_id{i}, option_val{i}" for i in range(5))
        values = ", ".join(f"{option}, {value}" for option, value in padded)
        statements.append(
            f"INSERT INTO inventory (char_id, nameid, amount, equip, identify, refine, card0, {columns}) "
            f"VALUES ({char_id}, {item}, 1, {location}, 1, {refine}, {card}, {values})")
    db.run(database=zerolab.DB_NAME, sql=";\n".join(statements) + ";")
    print(f"ZeroWizard: {len(GEAR)} items given and equipped")


if __name__ == "__main__":
    give(config.database())
