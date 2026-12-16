// The preview is a WebP. Use the label gutter in the image's native coordinates.
// Columns share a boundary label. Only the last column lacks a following label.
function measureRegions(image) {
  const pitch = 253;
  const width = image.naturalWidth;
  const height = image.naturalHeight;
  const columns = (width - 50) / pitch;
  if (!Number.isInteger(columns) || columns < 1 || columns > 1000 || height > 8192) return [];

  const strip = document.createElement("canvas");
  strip.width = 16;
  strip.height = height;
  const ctx = strip.getContext("2d", {willReadFrequently: true});
  const regions = [];
  let columnStart = 1;
  for (let column = 0; column < columns; column++) {
    const x = column * pitch;
    ctx.drawImage(image, x + 45, 0, 16, height, 0, 0, 16, height);
    const pixels = ctx.getImageData(0, 0, 16, height).data;
    const groups = [];
    for (let y = height - 1; y >= 0; y--) {
      for (let i = y * 64; i < (y + 1) * 64; i += 4) {
        if (Math.min(pixels[i], pixels[i+1], pixels[i+2]) < 130) continue;
        const previous = groups.at(-1);
        if (previous && previous.top - y <= 3) previous.top = y;
        else groups.push({bottom: y, top: y});
        break;
      }
    }
    // Wide laser highlights can enter the gutter. Label digits are 12 pixels high.
    const labels = groups.filter(g => g.bottom - g.top >= 4 && g.bottom - g.top <= 13)
      .map(g => g.bottom - 6);
    const last = column === columns - 1;
    if (!labels.length || Math.abs(labels[0] - (height - 10)) > 3 ||
        (!last && labels.length < 2)) return [];
    for (let j = 0; j < labels.length; j++) {
      const bottom = labels[j];
      const top = labels[j+1] ?? Math.max(0, 2 * bottom - (labels[j-1] ?? (bottom + 200)));
      if (top >= bottom) return [];
      // The top number is repeated at the foot of the next column.
      const boundary = !last && j === labels.length - 1;
      regions.push({number: columnStart + j, x: x + 29, top: boundary ? bottom - 20 : top,
        bottom, boundary});
    }
    columnStart += labels.length - 1;
  }
  return regions;
}

function measureAt(regions, x, y) {
  // Near a printed number, select that number even on the shared boundary.
  const label = regions.find(r => x >= r.x && x < r.x + 51 && Math.abs(y - r.bottom) <= 16);
  return label ?? regions.find(r => x >= r.x && x < r.x + 191 && y >= r.top && y <= r.bottom);
}

if (typeof module !== "undefined") module.exports = {measureAt, measureRegions};
