// Rendert die SVGs aus origami.py mit Chromium zu PNG, vier gleichzeitig.
const { chromium } = require('playwright'), fs = require('fs');
const [dir, ...jobs] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch();
  await Promise.all([0, 1, 2, 3].map(async () => {
    for (let j; (j = jobs.shift());) {
      const [n, k] = j.split(':'), s = fs.readFileSync(`${dir}/${n}.svg`, 'utf8'), [, w, h] = s.match(/width="(\d+)" height="(\d+)"/);
      const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +k });
      await p.setContent('<body style="margin:0">' + s.replace('<svg', '<svg style="display:block"'));
      await p.screenshot({ path: `${dir}/${n}.png`, omitBackground: true }); await p.close();
    }
  }));
  await b.close();
})();
