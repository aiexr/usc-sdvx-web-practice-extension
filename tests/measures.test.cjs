const test = require("node:test");
const assert = require("node:assert/strict");
const {measureRegions, measureAt} = require("../extension/measures");

// Synthetic label strips, including a wide highlight crossing the gutter.
function detect(strips) {
  const ctx = {
    drawImage(_, x) { this.index = (x - 45) / 253; },
    getImageData() {
      const data = new Uint8ClampedArray(1400 * 64);
      for (const bottom of strips[this.index]) data.fill(220,(bottom-5)*64,(bottom+7)*64);
      data.fill(255,460*64,515*64);
      return {data};
    }
  };
  global.document = {createElement: () => ({getContext: () => ctx})};
  return measureRegions({naturalWidth:50 + 253 * strips.length, naturalHeight:1400});
}

test("the last label starts the next column, with variable measure lengths", () => {
  const bars = detect([[1390,1000,611,222], [1390,1100,785,619], [1390,1000]]);
  assert.deepEqual(bars.map(b=>b.number),[1,2,3,4,4,5,6,7,7,8]);
  assert.equal(measureAt(bars,53,615).number,3);
  assert.equal(measureAt(bars,53,222).number,4);
  assert.equal(measureAt(bars,306,1390).number,4);
  assert.equal(measureAt(bars,389,920).number,5);
  assert.equal(measureAt(bars,135,100),undefined);
  assert.equal(measureAt(bars,250,1000),undefined);
});

test("a missing gutter or an unfamiliar image shape disables guessed clicks", () => {
  assert.deepEqual(detect([[1390,800],[]]),[]);
  assert.deepEqual(measureRegions({naturalWidth:777,naturalHeight:1400}),[]);
});
