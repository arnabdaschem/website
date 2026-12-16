# How to update your website

Every change you save on GitHub goes live by itself within a minute or two.

## Add a news item
1. Open `_data/news.yml` on GitHub and click the pencil icon.
2. At the top of the list, add two lines like these (newest first):

   ```
   - date: Jan 2027
     text: Defended my Ph.D. thesis!
   ```
   Keep the dash, the two spaces before `text`, and the colon after each word.
3. Click **Commit changes**.

## Change any text on the page
All the page text is in `index.html`. Click the pencil icon, find the sentence, edit it, and click **Commit changes**.

## Change text on another page
Each page has its own folder: `research/`, `publications/`, `code/`, `journey/`, `teaching/`, `gallery/`, `news/`.
Open the folder, then `index.html`, click the pencil icon, edit, and click **Commit changes**.

## Change your portrait
Upload a new file called `arnab.jpg` into `assets/img/`, replacing the old one.

## Add a photo to the gallery
1. Upload the photo into `assets/img/gallery/` (a short name with no spaces, such as `new-talk.jpg`).
2. Open `gallery/index.html`, click the pencil icon, and copy one existing `<figure> … </figure>` block.
3. Paste it where you want the photo, change both file names to your new one, and change the caption.
4. Click **Commit changes**.

## Add a new tool to the Code page
The Code page builds itself from `_data/code-tools.yml`, just like the news list.
1. Open `_data/code-tools.yml` on GitHub and click the pencil icon.
2. Copy one whole tool block (from `- name:` down to `year:`) and paste it at the end of the list.
3. Change the values. Keep every value in "double quotes" and keep the spaces at the start of each line.
   Leave out `zip` until the tool has a release. Always leave out `doi`: it is added by itself (see below).
4. Click **Commit changes**. The page updates by itself within a minute or two.

To change a tool's description, edit its `description` line in the same file.
To change the page heading or subtitle, edit the top lines of `code/index.html`.

A new release of an existing tool needs no website change: the Download button always gets the latest version.

## Zenodo DOIs (automatic)
Once per new tool, before its first release:
1. On [zenodo.org](https://zenodo.org), open **GitHub** from your account menu, click **Sync now**, and turn on the switch next to the repository.
2. Copy `.github/workflows/zenodo-doi.yml` from `gaussian-geom` into the new repository, unchanged.

Then publish the release. Zenodo creates the DOI, the tool's README and `CITATION.cff` get it within about half an hour, and the Code page gets it within about three hours.
To update the Code page right away: **Actions** > **Add Zenodo DOIs to the Code page** > **Run workflow**.

Later releases keep the same "all versions" DOI, so nothing needs to change.
If this website's repository has no activity for 60 days, GitHub pauses the timed check. Turn it back on from the same Actions page.
