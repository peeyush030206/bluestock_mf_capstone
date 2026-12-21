# Inspect the Day 2 database

Build the database using the [project instructions](../README.md). Open data/db/bluestock_mf.db in a SQLite client. Run the statements in queries.sql one at a time, or open reports/local/query_results.html in a browser to see the saved output. In the SQLite command-line client, run the following from the project root.

    sqlite3 -readonly data/db/bluestock_mf.db
    .headers on
    .mode column
    .read sql/queries.sql
    .quit

Use schema.sql only when creating a fresh database. It defines tables, checks, keys, indexes and a view. The ETL script executes it before loading rows through SQLAlchemy.

Query 01 ranks five scheme plans in the undated performance file. Query 09 reports house-level assets at the latest common snapshot. These two sources have different coverage.

The view v_nav_calendar gives a daily series within each plan's input period. A filled date carries the previous observed price with its original date. For an example, select the weekend of 8 and 9 January 2022.

    SELECT amfi_code, nav_date, nav, source_date, is_filled
    FROM v_nav_calendar
    WHERE amfi_code = '100016'
      AND nav_date BETWEEN '2022-01-07' AND '2022-01-10'
    ORDER BY nav_date;

Use fact_nav for the average of observed NAV values in query 02. This gives each reported price one vote in the monthly mean.
