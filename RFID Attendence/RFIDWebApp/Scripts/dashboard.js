import { initializeApp } from "https://www.gstatic.com/firebasejs/9.22.0/firebase-app.js";
import { getDatabase, ref, onValue, set, push, update, remove } from "https://www.gstatic.com/firebasejs/9.22.0/firebase-database.js";

const firebaseConfig = {
  databaseURL: "https://attendanceapp-466a9-default-rtdb.firebaseio.com"
};

const app = initializeApp(firebaseConfig);
const db = getDatabase(app);

let users = {};
let logs = {};

onValue(ref(db, 'rfid/users'), (snapshot) => {
  users = snapshot.val() || {};
  renderTable();
});

onValue(ref(db, 'rfid/logs'), (snapshot) => {
  logs = snapshot.val() || {};
  renderTable();
});

// -------- HANDLE SCAN ------------------------------------------------------------
onValue(ref(db, 'rfid/scanned'), (snapshot) => {
  const uid = snapshot.val();
  if (!uid) return;

  const now = new Date();
  const timeStr = now.toLocaleTimeString();

  // Check if user is already signed in
  onValue(ref(db, 'rfid/active/' + uid), (activeSnap) => {
    const logKey = activeSnap.val();

    if (!logKey) {
      // First tap — Time In
      const newLog = push(ref(db, 'rfid/logs'));
      set(newLog, { uid, timeIn: timeStr, timeOut: '-' });
      set(ref(db, 'rfid/active/' + uid), newLog.key);
      console.log('Time In: ' + uid);
    } else {
      // Second tap — Time Out
      update(ref(db, 'rfid/logs/' + logKey), { timeOut: timeStr });
      remove(ref(db, 'rfid/active/' + uid));
      console.log('Time Out: ' + uid);
    }

    // Clear scanned
    set(ref(db, 'rfid/scanned'), '');
  }, { onlyOnce: true });
});

//---------------------------------------------------------------------------

function renderTable() {
  const tbody = document.getElementById('logTable');
  const entries = Object.values(logs);
  const totalUsers = Object.keys(users).length;
  const onParade = entries.filter(log => log.timeIn && (!log.timeOut || log.timeOut === '-')).length;
  const offParade = totalUsers - onParade;

  document.getElementById('onParade').textContent = onParade;
  document.getElementById('offParade').textContent = offParade;
  document.getElementById('totalUsers').textContent = totalUsers;
  // -------------------------

  if (entries.length === 0) {
    tbody.innerHTML = '<tr><td colspan="4">No logs yet</td></tr>';
    return;
  }

  entries.sort((a, b) => (b.timestamp || 0) - (a.timestamp || 0));

  tbody.innerHTML = entries.map((log, index) => {
    const user = users[log.uid] || {};
    const name = user.name || 'Unknown (' + log.uid + ')';
    return `<tr>
      <td>${index + 1}</td>
      <td>${name}</td>
      <td>${log.timeIn || '-'}</td>
      <td>${log.timeOut || '-'}</td>
    </tr>`;
  }).join('');

}

//-------------------------------------------------------------------------------------------

// -------- EXPORT TO EXCEL --------
// Converts current log table to Excel and downloads it
function exportLog() {
  const entries = Object.values(logs);

  if (entries.length === 0) {
    alert("No logs to export!");
    return;
  }

  const date = new Date().toLocaleDateString('en-IN', {
    weekday: 'long', year: 'numeric', month: 'long', day: 'numeric'
  });

  const rows = entries.map((log) => {
    const user = users[log.uid] || {};
    return {
      Name: user.name || 'Unknown',
      'Service No.': user.sno || '-',
      'Time In': log.timeIn || '-',
      'Time Out': log.timeOut || '-'
    };
  });

  const ws = XLSX.utils.json_to_sheet([]);

  // Add date at top before data
  XLSX.utils.sheet_add_aoa(ws, [['Attendance Log'], [date], []], { origin: 'A1' });
  XLSX.utils.sheet_add_json(ws, rows, { origin: 'A4' });

  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, ws, 'Attendance');

  const filename = new Date().toLocaleDateString('en-IN').replace(/\//g, '-');
  XLSX.writeFile(wb, 'Attendance_' + filename + '.xlsx');
}

// -------- CLEAR LOG --------
// Deletes all logs and active sessions from Firebase
function clearLog() {
  if (!confirm("Clear all logs? This cannot be undone.")) return;

  set(ref(db, 'rfid/logs'), null);
  set(ref(db, 'rfid/active'), null);
  set(ref(db, 'rfid/scanned'), '');
}
//----------------------------------------------------------------------

function goHome() { window.location.href = "index.html"; }
window.goHome = goHome;
window.exportLog = exportLog;
window.clearLog = clearLog;

// Display today's date on dashboard
document.getElementById('log-date').textContent = new Date().toLocaleDateString('en-IN', {
  weekday: 'long', year: 'numeric', month: 'long', day: 'numeric'
});

lucide.createIcons();