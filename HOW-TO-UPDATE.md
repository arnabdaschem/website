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
1. Open `code/index.html` and click the pencil icon.
2. Copy one whole `<li> … </li>` block (from `<li>` down to its matching `</li>`).
3. Paste it right after that block, then change the name, the description, the two links and the "How to cite" line.
   The download link has this pattern (only the repo name and zip name change):
   `https://github.com/arnabdaschem/REPO-NAME/releases/latest/download/ZIP-NAME.zip`
4. Click **Commit changes**.

A new release of an existing tool needs no website change: the download button always gets the latest version.
