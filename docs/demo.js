// A synthetic task list. This page has no connection to the desktop runtime.
const modes = [...document.querySelectorAll('.switch button')];
const filter = document.querySelector('#filter');
const closedTask = document.querySelector('#closed');
const statusText = document.querySelector('[role=status]');
const descriptions = {
  'Dry-run': statusText.textContent,
  Guide: 'Your turn. Select “Open only” above. Glide can highlight the control while you make the change.',
  Background: 'Glide selects the filter inside the app. Two tasks remain and you keep your pointer.',
  Drive: 'With Drive allowed, Glide moves the pointer and clicks the filter. Moving your mouse takes control back.'
};

function showOpen(enabled) {
  filter.setAttribute('aria-pressed', String(enabled));
  closedTask.hidden = enabled;
}

for (const button of modes) {
  button.addEventListener('click', () => {
    const mode = button.textContent;
    modes.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    filter.disabled = mode !== 'Guide';
    showOpen(mode === 'Background' || mode === 'Drive');
    statusText.textContent = descriptions[mode];
  });
}

filter.addEventListener('click', () => {
  showOpen(!closedTask.hidden);
  statusText.textContent = closedTask.hidden
    ? 'Two open tasks remain. What changed in the list? Select the filter again to compare.'
    : descriptions.Guide;
});
