<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>جدول المباريات</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: sans-serif; }
        body { background-color: #0b0f19; color: #ffffff; padding: 12px; }
        .header {
            display: flex; justify-content: space-between; align-items: center;
            background: #151c2c; padding: 12px 16px; border-radius: 10px;
            margin-bottom: 12px; border: 1px solid #232d42;
        }
        .header h2 { font-size: 18px; color: #38bdf8; }
        .tabs { display: flex; gap: 6px; }
        .tab-btn {
            background: #0f172a; color: #94a3b8; border: 2px solid #232d42;
            padding: 6px 14px; border-radius: 8px; font-weight: bold; font-size: 13px;
        }
        .tab-btn.active, .tab-btn:focus {
            background: #e50914; color: #ffffff; border-color: #e50914; outline: none;
        }
        .day-title {
            background: #1e293b; color: #38bdf8; padding: 7px 12px; border-radius: 6px;
            margin: 12px 0 8px 0; font-size: 14px; font-weight: bold; border-right: 4px solid #e50914;
        }
        .match-card {
            background: #151c2c; border: 2px solid #232d42; border-radius: 10px;
            padding: 12px 14px; margin-bottom: 8px; display: flex;
            align-items: center; justify-content: space-between;
        }
        .match-card:focus, .match-card:hover {
            border-color: #e50914; background: #1e293b; outline: none;
        }
        .meta { width: 26%; font-size: 12px; color: #94a3b8; }
        .channel {
            display: inline-block; background: #0f172a; color: #38bdf8;
            padding: 3px 8px; border-radius: 5px; margin-top: 5px; font-weight: bold;
        }
        .teams { width: 54%; display: flex; align-items: center; justify-content: center; gap: 10px; }
        .team { width: 42%; display: flex; align-items: center; gap: 8px; font-weight: bold; font-size: 14px; }
        .team.home { justify-content: flex-end; text-align: left; }
        .team.away { justify-content: flex-start; text-align: right; }
        .team img { width: 28px; height: 28px; object-fit: contain; }
        .score-box { background: #0b0f19; padding: 6px 10px; border-radius: 6px; text-align: center; min-width: 75px; }
        .score { font-size: 16px; font-weight: bold; }
        .live { color: #ef4444; font-size: 11px; font-weight: bold; }
        .upcoming { color: #22c55e; font-size: 11px; }
        .finished { color: #64748b; font-size: 11px; }
        .btn-watch {
            background: #e50914; color: #fff; border: none; padding: 8px 12px;
            border-radius: 6px; font-weight: bold; font-size: 13px;
        }
    </style>
</head>
<body>

<div class="header">
    <h2>⚽ جدول المباريات (GMT+1)</h2>
    <div class="tabs">
        <button class="tab-btn active" onclick="filterDay('all', this)">الكل</button>
        <button class="tab-btn" onclick="filterDay('today', this)">اليوم</button>
        <button class="tab-btn" onclick="filterDay('tomorrow', this)">الغد</button>
    </div>
</div>

<div id="matches-container">
    <p style="text-align:center; padding:30px; color:#94a3b8;">جاري التحميل...</p>
</div>

<script>
var allMatches = [];
var currentFilter = 'all';

function loadLocalJson() {
    var xhr = new XMLHttpRequest();
    xhr.open('GET', 'matches.json?t=' + Date.now(), true);
    xhr.onreadystatechange = function() {
        if (xhr.readyState === 4 && xhr.status === 200) {
            try {
                var data = JSON.parse(xhr.responseText);
                allMatches = data.matches || [];
                renderMatches();
            } catch (e) {}
        }
    };
    xhr.send();
}

function filterDay(day, btn) {
    currentFilter = day;
    var btns = document.querySelectorAll('.tab-btn');
    for (var i = 0; i < btns.length; i++) btns[i].className = 'tab-btn';
    btn.className = 'tab-btn active';
    renderMatches();
}

function renderMatches() {
    var container = document.getElementById('matches-container');
    container.innerHTML = '';

    var filtered = [];
    for (var i = 0; i < allMatches.length; i++) {
        if (currentFilter === 'all' || allMatches[i].day === currentFilter) {
            filtered.push(allMatches[i]);
        }
    }

    if (filtered.length === 0) {
        container.innerHTML = '<p style="text-align:center; padding:30px; color:#94a3b8;">لا توجد مباريات متاحة حالياً.</p>';
        return;
    }

    var groups = [
        { key: 'today', title: '📅 مباريات اليوم (GMT+1)' },
        { key: 'tomorrow', title: '📅 مباريات الغد (GMT+1)' }
    ];

    for (var g = 0; g < groups.length; g++) {
        var group = groups[g];
        var list = [];
        for (var m = 0; m < filtered.length; m++) {
            if (filtered[m].day === group.key) list.push(filtered[m]);
        }
        if (list.length === 0) continue;

        list.sort(function(a, b) {
            var order = { 'in': 1, 'pre': 2, 'post': 3 };
            var diff = (order[a.state] || 4) - (order[b.state] || 4);
            return diff !== 0 ? diff : a.time.localeCompare(b.time);
        });

        var titleDiv = document.createElement('div');
        titleDiv.className = 'day-title';
        titleDiv.innerText = group.title;
        container.appendChild(titleDiv);

        for (var idx = 0; idx < list.length; idx++) {
            var ev = list[idx];
            var scoreText = (ev.state === 'in' || ev.state === 'post') ? (ev.home_score + ' - ' + ev.away_score) : ev.time;

            var statusHtml = '<div class="upcoming">قادمة</div>';
            if (ev.state === 'in') statusHtml = '<div class="live">● مباشر (' + ev.clock + ')</div>';
            else if (ev.state === 'post') statusHtml = '<div class="finished">انتهت</div>';

            var card = document.createElement('div');
            card.className = 'match-card';
            card.tabIndex = 0;
            card.setAttribute('data-channel', ev.channel);
            card.onclick = function() { searchInApp(this.getAttribute('data-channel')); };

            card.innerHTML =
                '<div class="meta"><div>🏆 ' + ev.league + '</div><div class="channel">📺 ' + ev.channel + '</div></div>' +
                '<div class="teams">' +
                    '<div class="team home"><span>' + ev.home_name + '</span><img src="' + ev.home_logo + '"></div>' +
                    '<div class="score-box"><div class="score">' + scoreText + '</div>' + statusHtml + '</div>' +
                    '<div class="team away"><img src="' + ev.away_logo + '"><span>' + ev.away_name + '</span></div>' +
                '</div>' +
                '<button class="btn-watch">مشاهدة ▶</button>';

            container.appendChild(card);
        }
    }
}

function searchInApp(channelName) {
    var query = channelName.split(' ')[0];
    for (var key in window) {
        try {
            if (window[key] && typeof window[key].showToast === 'function') {
                window[key].showToast(query);
                return;
            }
        } catch (e) {}
    }
}

loadLocalJson();
</script>
</body>
</html>
