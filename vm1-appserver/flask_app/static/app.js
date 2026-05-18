// Tab navigation
document.addEventListener('DOMContentLoaded', function() {

    // Tabs
    var tabBar = document.getElementById('tabBar');
    if (tabBar) {
        tabBar.addEventListener('click', function(e) {
            var el = e.target;
            if (!el.classList.contains('tab')) return;
            var name = el.getAttribute('data-tab');
            if (!name) return;
            document.querySelectorAll('.tab').forEach(function(t) {
                t.classList.remove('active');
            });
            document.querySelectorAll('.page').forEach(function(p) {
                p.classList.remove('active');
            });
            var page = document.getElementById('tab-' + name);
            if (page) page.classList.add('active');
            el.classList.add('active');
        });
    }

    // Spark buttons
    function runSpark(statusId) {
        var s = document.getElementById(statusId);
        if (s) s.innerHTML = 'Running...';
        fetch('/run_spark', { method: 'POST' })
            .then(function(r) { return r.json(); })
            .then(function(d) {
                var msg = d.status === 'ok'
                    ? 'Done: ' + d.analyzed + ' types'
                    : 'Error: ' + d.message;
                if (s) s.innerHTML = msg;
                if (d.status === 'ok') {
                    setTimeout(function() { location.reload(); }, 1500);
                }
            });
    }

    var sb1 = document.getElementById('sparkBtn1');
    var sb2 = document.getElementById('sparkBtn2');
    if (sb1) sb1.addEventListener('click', function() { runSpark('spark-status'); });
    if (sb2) sb2.addEventListener('click', function() { runSpark('spark-status2'); });

    // Add event button
    var addBtn = document.getElementById('addEventBtn');
    if (addBtn) {
        addBtn.addEventListener('click', function() {
            var data = {
                message: document.getElementById('msg').value,
                event_type: document.getElementById('etype').value,
                source_ip: document.getElementById('src_ip').value,
                target_ip: document.getElementById('tgt_ip').value
            };
            fetch('/add_event', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            }).then(function() { location.reload(); });
        });
    }

    // Simulation buttons
    document.querySelectorAll('[data-sim]').forEach(function(btn) {
        btn.addEventListener('click', function() {
            var type = this.getAttribute('data-sim');
            var log = document.getElementById('sim-log');
            if (log) log.innerHTML = 'Running: ' + type + '...\n';
            fetch('/simulate/' + type, { method: 'POST' })
                .then(function(r) { return r.json(); })
                .then(function(d) {
                    if (log) {
                        log.innerHTML += 'Done: ' + d.message + '\n';
                        log.innerHTML += 'Events: ' + d.count + '\n';
                        log.innerHTML += new Date().toLocaleTimeString();
                    }
                    setTimeout(function() { location.reload(); }, 2000);
                });
        });
    });

});
