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
Each page has its own folder: `research/`, `publications/`, `journey/`, `teaching/`, `gallery/`, `news/`.
Open the folder, then `index.html`, click the pencil icon, edit, and click **Commit changes**.

## Change your portrait
Upload a new file called `arnab.jpg` into `assets/img/`, replacing the old one.

## Add a photo to the gallery
1. Upload the photo into `assets/img/gallery/` (a short name with no spaces, such as `new-talk.jpg`).
2. Open `gallery/index.html`, click the pencil icon, and copy one existing `<figure> … </figure>` block.
3. Paste it where you want the photo, change both file names to your new one, and change the caption.
4. Click **Commit changes**.
