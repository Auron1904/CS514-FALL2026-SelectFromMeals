# Deploy to Vercel with TiDB Cloud

A preview deployment on Vercel (free Hobby plan) backed by a free TiDB Cloud Starter database. Local development is unchanged: local MySQL, `python run.py`, no TLS.

1. **Create the database.** Sign up at https://tidbcloud.com and create a free **Starter** cluster (no credit card needed). On the cluster page, check the TiDB version: it must be 6.6 or newer, because deleting a meal relies on `ON DELETE CASCADE`.

2. **Copy the connection values.** Click **Connect** and note:
   - Host
   - Port: `4000`
   - User, including its prefix, e.g. `xxxx.root`
   - Password (generate one if asked)

   On Windows, download the CA certificate https://letsencrypt.org/certs/isrgrootx1.pem for the `mysql` command line. On macOS it's `/etc/ssl/cert.pem`, and on Debian/Ubuntu it's `/etc/ssl/certs/ca-certificates.crt`.

3. **Build the schema on TiDB.** Run the four scripts in this order. `schema.sql` creates the `select_from_meals` database and drops any existing tables in it.

   ```bash
   mysql -h <host> -P 4000 -u '<prefix>.root' -p --ssl-mode=VERIFY_IDENTITY --ssl-ca=<path to CA file> < database/schema.sql
   mysql -h <host> -P 4000 -u '<prefix>.root' -p --ssl-mode=VERIFY_IDENTITY --ssl-ca=<path to CA file> < database/views.sql
   mysql -h <host> -P 4000 -u '<prefix>.root' -p --ssl-mode=VERIFY_IDENTITY --ssl-ca=<path to CA file> < database/migrations/001_add_password_hash.sql
   mysql -h <host> -P 4000 -u '<prefix>.root' -p --ssl-mode=VERIFY_IDENTITY --ssl-ca=<path to CA file> < database/migrations/002_add_goals.sql
   ```

   In MySQL Workbench, set the connection's SSL option to **Require** (with the CA file), then open and run each script in the same order. If a script errors, stop and note the message.

4. **Load the foods into TiDB.** From the repo root, with the venv active:
   1. Rename your local `.env` to `.env.local-backup`.
   2. Create a temporary `.env` with the TiDB values:
      ```
      DB_HOST=<host>
      DB_PORT=4000
      DB_USER=<prefix>.root
      DB_PASSWORD=<password>
      DB_NAME=select_from_meals
      DB_SSL=true
      SECRET_KEY=<any value>
      ```
   3. Run `python -m database.load_foods`. Expected output: `Loaded 7409 foods.`
   4. Delete the temporary `.env` and rename `.env.local-backup` back to `.env`.

5. **Set the Vercel environment variables.** Import the repository at https://vercel.com/new (or run `vercel link` from the repo folder). In **Settings > Environment Variables**, add these for the **Preview** environment:
   - `SECRET_KEY`: a new random value from `python -c "import secrets; print(secrets.token_hex(32))"`
   - `DB_HOST`, `DB_PORT` (`4000`), `DB_USER`, `DB_PASSWORD`: from step 2
   - `DB_NAME`: `select_from_meals`
   - `DB_SSL`: `true`

   Leave `DB_SSL_CA` unset so the system's CA certificates are used.

6. **Deploy a preview.** Install the CLI (`npm i -g vercel`), then from the repo folder run:

   ```bash
   vercel
   ```

   Don't add `--prod`. Open the preview URL, register an account, then search a food, log a meal and open the diary. Check that the page is styled (CSS loads from `/static/...`) and that deleting a meal works.

**If the build fails or the page has no styling,** remove `buildCommand` from `vercel.json` and deploy again. Flask then serves `/static` itself.
