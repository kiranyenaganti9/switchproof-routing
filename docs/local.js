'use strict';
// This helper never reads a file until the user explicitly selects one.
const el = id => document.getElementById(id);
function downloadText(text, name, type) {
  const url = URL.createObjectURL(new Blob([text], {type}));
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}
function importBox(apply) {
  const box = el('import'), area = el('csv'), message = el('error'), file = el('file');
  let revision = 0;
  const invalidate = () => { revision++; message.textContent = ''; el('submit').disabled = false; };
  el('open').onclick = () => { invalidate(); box.showModal(); area.focus(); };
  el('cancel').onclick = () => box.close();
  box.onclose = () => { invalidate(); area.value = ''; file.value = ''; };
  area.oninput = () => { invalidate(); file.value = ''; };
  file.onchange = async () => {
    invalidate();
    const f = file.files[0], current = revision;
    if (!f) return;
    area.value = '';
    el('submit').disabled = true;
    try {
      if (f.size > 1048576) throw new Error('Select a file no larger than 1 MiB.');
      const data = new TextDecoder('utf-8', {fatal:true}).decode(await f.arrayBuffer());
      if (current === revision) area.value = data;
    } catch (e) {
      if (current === revision) message.textContent = f.size > 1048576 ? e.message : 'Could not read the file. Use UTF-8 CSV.';
    } finally {
      if (current === revision) el('submit').disabled = false;
    }
  };
  el('submit').onclick = () => {
    try {
      if (!area.value.trim()) throw new Error('Choose a CSV file or paste your rows.');
      apply(area.value);
      box.close();
    } catch (e) { message.textContent = e.message; }
  };
}
