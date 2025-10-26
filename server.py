from flask import Flask, jsonify, send_from_directory, render_template_string
import csv
import os

app = Flask(__name__)

CSV_FILE = "resume_scores.csv"
TXT_DIR = "."  # directory where your *.txt resumes are stored

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Resume Scores Dashboard</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<style>
  body { background-color: #f5f5f5; font-family: "Calibri", sans-serif; color: #333; padding: 20px; }
  h2 { font-weight: 600; margin-bottom: 20px; }
  table { border-radius: 8px; overflow: hidden; width: 100%; }
  thead th { background-color: #e0e0e0; white-space: normal; word-wrap: break-word; text-align: center; text-transform: capitalize; }
  tbody tr:nth-child(odd) { background-color: #ffffff; }
  tbody tr:nth-child(even) { background-color: #f0f0f0; }
  td.filename-cell { white-space: nowrap; font-weight: 500; }
  a.file-link { text-decoration: none; font-weight: 600; color: #0d6efd; }
  a.file-link:hover { text-decoration: underline; }
  mark { background-color: #ffe58a; padding: 0; }
  input.bias-input { width: 60px; text-align: center; }
</style>
</head>
<body>
<div class="container">
  <div class="d-flex justify-content-between align-items-center mb-3">
    <h2>📊 Resume Scores Dashboard</h2>
    <div>
      <button id="resetBiasBtn" class="btn btn-secondary me-2">Reset Bias</button>
      <button id="sortBtn" class="btn btn-primary">Sort by Average ⬆️</button>
    </div>
  </div>

  <div class="d-flex justify-content-between align-items-center mb-3">
    <input type="text" id="searchBox" class="form-control" placeholder="Search..." />
    <small class="text-muted ms-3">Press Enter / Shift+Enter to navigate results</small>
  </div>

  <div class="table-responsive">
    <table id="resumeTable" class="table table-hover align-middle">
      <thead></thead>
      <tbody></tbody>
    </table>
  </div>
</div>

<div class="modal fade" id="textModal" tabindex="-1" aria-hidden="true">
  <div class="modal-dialog modal-lg modal-dialog-centered modal-dialog-scrollable">
    <div class="modal-content">
      <div class="modal-header">
        <h5 class="modal-title" id="modalTitle"></h5>
        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
      </div>
      <div class="modal-body"><pre id="modalContent" class="p-3"></pre></div>
    </div>
  </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
<script>
let allRows = [];
let originalHTML = [];
let matches = [];
let matchIndex = -1;
let data = []; // store original CSV data
let sortAscending = true; // toggle sorting

async function loadCSV() {
  const response = await fetch('/data');
  if (!response.ok) return { headers: [], data: [] };
  data = await response.json();
  if (!data.length) return { headers: [], data: [] };
  const headers = Object.keys(data[0]);
  return { headers, data };
}

function formatHeader(header) { return header.replace(/_/g,' ').replace(/\b\w/g,l=>l.toUpperCase()); }

function renderTable(headers, rawData) {
  const thead = document.querySelector('#resumeTable thead');
  const tbody = document.querySelector('#resumeTable tbody');

  const scoreHeaders = headers.filter(h => h !== "filename");
  const orderedHeaders = ["filename", ...scoreHeaders, "average"];
  
  thead.innerHTML = "<tr>" + orderedHeaders.map(h => {
    if(h==="filename") return `<th>${formatHeader(h)}</th>`;
    if(h==="average") return `<th>${formatHeader(h)}</th>`;
    return `<th>
              <div>${formatHeader(h)}</div>
              <input class="bias-input" type="number" value="1" step="0.1" data-col="${h}" />
            </th>`;
  }).join('') + "</tr>";

  tbody.innerHTML = rawData.map((rowObj, idx) => {
    const file = rowObj.filename;
    const displayName = file.split('-').map(word=>word.charAt(0).toUpperCase()+word.slice(1)).join(' ');
    const link = `<a href="#" class="file-link" data-file="${file}.txt">${displayName}</a>`;
    const cells = scoreHeaders.map(h => `<td data-col="${h}">${parseFloat(rowObj[h]).toFixed(2)}</td>`).join('');
    const avg = (scoreHeaders.reduce((sum,h)=>sum + parseFloat(rowObj[h]||0),0)/scoreHeaders.length).toFixed(2);
    return `<tr><td class="filename-cell">${link}</td>${cells}<td class="average-cell">${avg}</td></tr>`;
  }).join('');

  allRows = Array.from(tbody.querySelectorAll('tr'));
  originalHTML = allRows.map(r=>r.innerHTML);

  // Attach bias change event
  document.querySelectorAll('.bias-input').forEach(input => {
    input.addEventListener('input', updateAverages);
  });
}

function updateAverages() {
  const biases = {};
  document.querySelectorAll('.bias-input').forEach(input => {
    biases[input.dataset.col] = parseFloat(input.value)||1;
  });

  allRows.forEach((row,rowIndex)=>{
    const scoreCells = Array.from(row.querySelectorAll('td[data-col]'));
    let weightedSum=0;
    let totalBias=0;
    scoreCells.forEach(td=>{
      const col = td.dataset.col;
      const originalVal = parseFloat(data[rowIndex][col])||0;
      const factor = biases[col]||1;
      const newVal = originalVal * factor;
      td.textContent = newVal.toFixed(2);
      weightedSum += newVal;
      totalBias += factor;
    });
    row.querySelector('.average-cell').textContent = (weightedSum / totalBias).toFixed(2);
  });
}

// Reset all bias inputs to 1
function resetBias() {
  document.querySelectorAll('.bias-input').forEach(input=>input.value=1);
  updateAverages();
}

// Sort table by average
function sortTableByAverage() {
  allRows.sort((a,b)=>{
    const aVal = parseFloat(a.querySelector('.average-cell').textContent);
    const bVal = parseFloat(b.querySelector('.average-cell').textContent);
    return sortAscending ? aVal - bVal : bVal - aVal;
  });

  const tbody = document.querySelector('#resumeTable tbody');
  allRows.forEach(row=>tbody.appendChild(row)); // re-append sorted rows
  sortAscending = !sortAscending; // toggle
  document.getElementById('sortBtn').textContent = sortAscending ? "Sort by Average ⬆️" : "Sort by Average ⬇️";
}

// Highlight search matches
function highlightSearch(term) {
  matches=[]; matchIndex=-1;
  if(!term){
    allRows.forEach((row,idx)=>{
      row.style.display='';
      row.innerHTML=originalHTML[idx];
    });
    return;
  }
  const regex = new RegExp(`(${term})`, 'gi');
  allRows.forEach((row,idx)=>{
    let rowMatches=false;
    Array.from(row.cells).forEach((cell,i)=>{
      let text = cell.textContent;
      const newHTML = text.replace(regex,'<mark>$1</mark>');
      if(newHTML!==text) rowMatches=true;
      cell.innerHTML = newHTML;
    });
    row.style.display = rowMatches ? '' : 'none';
    if(rowMatches) matches.push(row);
  });
}

// Navigate highlighted rows
function navigateMatch(direction) {
  if(!matches.length) return;
  matchIndex = (matchIndex + direction + matches.length) % matches.length;
  matches.forEach(r=>r.classList.remove('table-warning'));
  const target = matches[matchIndex];
  target.classList.add('table-warning');
  target.scrollIntoView({behavior:'smooth',block:'center'});
}

// Load file content modal
async function loadFileContent(filename){
  try{
    const resp = await fetch('/file/'+filename);
    if(!resp.ok) throw new Error(await resp.text());
    const text = await resp.text();
    document.getElementById('modalTitle').innerText=filename;
    document.getElementById('modalContent').innerText=text;
    new bootstrap.Modal(document.getElementById('textModal')).show();
  }catch(e){ alert('Could not load file: '+filename); }
}

document.addEventListener('DOMContentLoaded',async()=>{
  const {headers, data: rawData} = await loadCSV();
  renderTable(headers, rawData);

  const searchBox=document.getElementById('searchBox');
  searchBox.addEventListener('input', e=>highlightSearch(e.target.value.trim()));
  searchBox.addEventListener('keydown', e=>{
    if(e.key==='Enter'){ e.preventDefault(); navigateMatch(e.shiftKey?-1:1); }
  });

  document.body.addEventListener('click', e=>{
    if(e.target.classList.contains('file-link')){
      e.preventDefault();
      loadFileContent(e.target.dataset.file);
    }
  });

  document.getElementById('resetBiasBtn').addEventListener('click', resetBias);
  document.getElementById('sortBtn').addEventListener('click', sortTableByAverage);
});
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_PAGE)

@app.route("/data")
def get_csv_data():
    if not os.path.exists(CSV_FILE):
        return jsonify({"error": f"{CSV_FILE} not found"}), 404
    with open(CSV_FILE,newline='',encoding='utf-8') as f:
        reader = csv.DictReader(f)
        return jsonify(list(reader))

@app.route("/file/<path:filename>")
def serve_file(filename):
    path = os.path.join(TXT_DIR,filename)
    if not os.path.exists(path):
        return f"{filename} not found",404
    return send_from_directory(TXT_DIR, filename)

if __name__=="__main__":
    app.run(host="0.0.0.0", port=8081, debug=True)
