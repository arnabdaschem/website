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
You never edit the list for this. The tool appears by itself after its first release.

1. Open [a new repository from the template](https://github.com/new?template_name=tool-template&template_owner=arnabdaschem), name it, choose **Public**, and create it.
2. Upload your script, `README.md` and `LICENSE.md`. About a minute later `CITATION.cff` appears by itself.
3. On [zenodo.org](https://zenodo.org), open **GitHub** from your account menu, click **Sync now**, and turn on the switch next to the repository.
4. In the repository, click **Releases**, then **Create a new release**. Type the tag `v1.0.0` and click **Publish release**.

The README and `CITATION.cff` get the DOI within about half an hour, and the Code page shows the tool within a few hours.
To update the Code page right away: **Actions** > **Update the Code page from Zenodo** > **Run workflow**.

**What the README should look like:** the first line is the title, such as `# geom: pull one geometry out of a Gaussian log file`, and the first paragraph says what the tool does. The citation and the Code page use these two.

**A new version of a tool:** upload the changed files and publish a release with the next number, such as `v1.1.0`. The DOI stays the same.

**To change the wording on the Code page:** edit the tool in `_data/code-tools.yml`. Your wording is never overwritten.
**To hide a tool:** put a `#` in front of every line of its block in that file.
To change the page heading or subtitle, edit the top lines of `code/index.html`.

**If GitHub emails you that a run failed:** open the link in the email. The message says what to do. The usual reason is that the Zenodo switch was off when the release was published.
If this website's repository has no activity for 60 days, GitHub pauses the timed check. Turn it back on from the Actions page.

### The template
`tool-template` holds one file, `.github/workflows/zenodo-doi.yml`. A repository made without the template only needs this file added:

```yaml
name: Citation and DOI
on:
  push:
    branches: [main]
  release:
    types: [published]
  workflow_dispatch:
permissions:
  contents: write
jobs:
  citation:
    uses: arnabdaschem/website/.github/workflows/tool-doi.yml@main
```
