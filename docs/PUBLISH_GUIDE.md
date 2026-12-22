# Publish guide — The Specialty Crop Margin Tracker

Same route as the Organic Certification Churn Explorer: its own repository on GitHub Pages,
then a Zenodo DOI through the GitHub integration. GitHub's REST API is blocked from Claude's
workspace, so settings and releases are done by you in the browser. About 30 minutes of your
time, plus waiting for the first data run (up to about an hour).

## 1. Create the repository (browser, 2 min)
1. github.com → New repository → Owner `Tlayem`, name `specialty-crop-margin-tracker`,
   Public, **no** README/licence/.gitignore (the package has them) → Create.

## 2. Push the code (one of two ways)
- **A. Let Claude push it.** Create a fine-grained token: GitHub → Settings → Developer settings →
  Fine-grained tokens → Generate. Repository access: only `specialty-crop-margin-tracker`.
  Permissions: Contents **Read and write**, Workflows **Read and write**. Expiry: 7 days.
  Paste it to Claude only when asked, then delete it after the push.
- **B. Upload it yourself.** Unzip the package, then on the empty repository page use
  "uploading an existing file" and drag in every file and folder **including** `.github`
  (turn on hidden files in File Explorer: View → Show → Hidden items). Commit to `main`.

## 3. Add your MyMarketNews key (browser, 1 min)
Repository → Settings → Secrets and variables → Actions → **New repository secret**
- Name: `MARS_API_KEY`  ·  Secret: your MyMarketNews API key → Add secret.
(The key never appears in the code, logs or site.)

## 4. Turn on Pages and run the first build (browser, 3 min + wait)
1. Settings → Pages → Build and deployment → Source: **GitHub Actions**.
2. Actions tab → if asked, "I understand my workflows, go ahead and enable them".
3. Actions → **Weekly rebuild** → Run workflow → tick **full_refresh** → Run workflow.
4. When it is green, open https://tlayem.github.io/specialty-crop-margin-tracker/ .
   If it is red, open the failed step, copy the last 30 lines and send them to Claude.
From then on it runs by itself every Monday at 05:17 Central.

## 5. Verify (your part — docs/VERIFY_CHECKLIST.md)
Work through items 1–12. Send Claude the schema report and QA report if anything looks off.
Then Settings → Secrets and variables → Actions → **Variables** tab → New repository variable
`SITE_FINAL` = `true`, and run the workflow again (full_refresh off). The DRAFT banner goes.

## 6. Release v1.0.0 and get the DOI (browser, 10 min)
1. zenodo.org → log in with GitHub → your name (top right) → GitHub → **Sync now** → switch
   **ON** for `Tlayem/specialty-crop-margin-tracker` only.
2. GitHub repository → Releases → Draft a new release → tag `v1.0.0` (create on publish),
   title `The Specialty Crop Margin Tracker v1.0.0`, notes: "First public release: weekly
   shipping-point to terminal spreads for 13 fresh-produce series, Jan 2024 onward." → Publish.
3. Wait a few minutes; the Zenodo GitHub page shows the new record and its DOI.
4. On the Zenodo record → Edit: creator name `Adesiyan, Taiwo Fausiyat`, ORCID
   0000-0002-2023-3624, affiliation Middle Tennessee State University; resource type Dataset
   (or Software); licence CC BY 4.0; keywords from CITATION.cff → Publish.
5. Send Claude the DOI. Claude puts it in the site's cite box, README and CITATION.cff
   (replacing the DOI placeholders), and the publish gate then passes.

## 7. Record it (same day)
- Evidence log row: title, URL, DOI, release date, repo URL.
- Save PDFs of the live site, the Zenodo record and the GitHub repository page.
- Future CV line (Interactive public resources):
  *The Specialty Crop Margin Tracker — shipping-point to terminal spreads by commodity, rebuilt
  on a schedule. https://tlayem.github.io/specialty-crop-margin-tracker/ (doi:10.5281/zenodo.25510875)*

## Later
Weekly data commits do **not** create Zenodo versions; only GitHub releases do. Cut a release
once a year (v1.1.0 each January) so citations can pin a data vintage.
