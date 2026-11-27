"""Run one SQL statement on the Zero lab database and print the rows."""
import sys
import config, zerolab

print(config.database().run(database=zerolab.DB_NAME, sql=sys.argv[1]))
