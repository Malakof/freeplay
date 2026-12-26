// With Playwright and Chromium installed, serve the repository over HTTP and run
// node site/tools/check_generator.cjs http://localhost:8000/
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

async function check(page) {
  const find = selector => page.locator(selector);
  const hits = () => find('.variation [data-hit]').evaluateAll(pads => pads.map(pad => Number(pad.dataset.step)));
  const seed = find('.seed input');
  const density = find('.density input');
  const generate = find('.generate');
  const xy = find('.xy [aria-checked=true]');

  await find('.phrase').waitFor();
  assert.deepEqual(await hits(), [1, 2, 3, 5, 13]);
  await generate.click();
  assert.equal(await seed.inputValue(), '3');
  assert.deepEqual(await hits(), [1, 3, 5, 9, 14]);
  await seed.press('Home');
  assert.deepEqual(await hits(), [1, 3, 5, 9, 13]);
  await seed.press('End');
  await generate.click();
  assert.equal(await seed.inputValue(), '1');

  await find('[data-mode=xy]').click();
  assert.equal(await xy.textContent(), '2,2');
  await generate.click();
  assert.equal(await xy.textContent(), '0,0');
  await xy.press('ArrowDown');
  await xy.press('ArrowRight');
  assert.deepEqual(await hits(), [1, 7, 9, 11, 16]);
  await generate.click();
  assert.equal(await xy.textContent(), '0,1');

  // Moving the only loop hit must preserve hand edits, even in the other mode.
  await find('.variation button').first().click();
  const edited = await hits();
  await find('[data-mode=mutate]').click();
  assert.match(await find('.generator-help').textContent(), /both fills/);
  await find('.original button').first().click();
  assert.ok(await generate.isDisabled());
  assert.deepEqual(await hits(), []);
  await find('.original button').nth(3).click();
  await find('[data-mode=xy]').click();
  assert.deepEqual(await hits(), edited);

  await density.press('End');
  assert.equal((await hits()).length, 16);
  assert.ok(await generate.isDisabled());
  await find('.variation button').first().click();
  await generate.press('Enter');
  assert.ok(await generate.isDisabled());
  assert.ok(await generate.evaluate(el => el === document.activeElement));
  await density.press('Home');
  const sparse = await hits();
  await generate.click();
  assert.equal((await hits()).length, 1);
  assert.notDeepEqual(await hits(), sparse);
  await find('.reset').click();
  assert.equal(await density.inputValue(), '5');
  assert.equal(await seed.inputValue(), '2');
  assert.deepEqual(await hits(), [1, 2, 3, 5, 13]);
}

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ reducedMotion: 'reduce' });
    await page.goto(process.argv[2]);
    await check(page);
    console.log('PASS fill generation, keyboard, edit recovery and reset');
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
