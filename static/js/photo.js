/* Shrinks the photo on the phone, then sends it straight away.
   Without this script, the plain form still works. */
(() => {
  const form = document.querySelector('.photo-form');
  const wait = form.querySelector('.photo-wait');
  const longEdge = 2000;

  const shrink = async (file) => {
    const image = await createImageBitmap(file);
    const scale = Math.min(1, longEdge / Math.max(image.width, image.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.round(image.width * scale);
    canvas.height = Math.round(image.height * scale);
    canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise((done) => canvas.toBlob(done, 'image/jpeg', 0.88));
    return new File([blob], 'hand.jpg', { type: 'image/jpeg' });
  };

  form.classList.add('ready');
  form.addEventListener('change', async (event) => {
    const input = event.target;
    if (!input.files.length) return;
    form.classList.add('busy');
    wait.textContent = '睇緊牌… Reading the tiles…';
    try {
      const files = new DataTransfer();
      files.items.add(await shrink(input.files[0]));
      input.files = files.files;
    } catch {
      // This browser can't open the photo, so let the server try.
    }
    form.submit();
  });

  // Coming back with the Back button starts afresh.
  window.addEventListener('pageshow', () => {
    form.reset();
    form.classList.remove('busy');
    wait.textContent = '';
  });
})();
