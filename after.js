'use strict';
// Prompts and references remain readable without JavaScript and offline.
for (const panel of document.querySelectorAll('.shot-prompt')) {
  const text = panel.querySelector('p');
  const button = document.createElement('button');
  const notice = document.createElement('small');
  notice.setAttribute('role', 'status');
  button.type = 'button';
  button.textContent = 'Copy prompt';
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(text.textContent);
      notice.textContent = 'Prompt copied.';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(text);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      notice.textContent = 'Prompt selected. Use your device’s Copy command.';
    }
  });
  panel.addEventListener('toggle', () => { notice.textContent = ''; });
  panel.append(button, notice);
}
