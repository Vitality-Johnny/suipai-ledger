/* 随拍记账 · 前端应用逻辑 */
(function() {
  'use strict';

  const API = {
    entries: '/api/entries',
    categories: '/api/entries/categories',
    stats: '/api/stats/summary',
    daily: '/api/stats/daily',
    byCategory: '/api/stats/by-category',
    budget: '/api/budget',
    ocr: '/api/ocr',
  };

  let state = {
    entries: [],
    categories: [],
    page: 1,
    hasMore: false,
    filter: 'all',
    search: '',
    currentOcr: null,
  };

  /* ========== 初始化 ========== */
  document.addEventListener('DOMContentLoaded', async () => {
    await loadCategories();
    setupEventListeners();
    setWeekLabel();
    await refreshAll();
  });

  /* ========== API 封装 ========== */
  async function apiGet(url) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }
  async function apiPost(url, data) {
    const r = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }
  async function apiDelete(url) {
    const r = await fetch(url, { method: 'DELETE' });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }

  /* ========== 分类 ========== */
  async function loadCategories() {
    const cats = await apiGet(API.categories);
    state.categories = cats;

    // 侧栏分类
    const sidebarList = document.getElementById('categoryList');
    sidebarList.innerHTML = cats.map(c =>
      `<div class="sidebar-item" data-cat-id="${c.id}">${c.icon} ${c.name} <span class="sbadge" id="catBadge-${c.id}">0</span></div>`
    ).join('');

    // OCR 和表单的下拉
    const selects = ['ocrCategory', 'formCategory'];
    selects.forEach(id => {
      const sel = document.getElementById(id);
      if (!sel) return;
      sel.innerHTML = cats.map(c =>
        `<option value="${c.id}">${c.icon} ${c.name}</option>`
      ).join('');
    });
  }

  /* ========== 日期工具 ========== */
  function setWeekLabel() {
    const now = new Date();
    const week = getWeekNumber(now);
    document.getElementById('weekLabel').textContent = `第${week}周`;
  }
  function getWeekNumber(d) {
    const start = new Date(d.getFullYear(), 0, 1);
    const diff = (d - start + (start.getTimezoneOffset() - d.getTimezoneOffset()) * 60000) / 86400000;
    return Math.ceil((diff + start.getDay() + 1) / 7);
  }
  function todayStr() { return new Date().toISOString().slice(0,10); }

  /* ========== 账目列表 ========== */
  async function loadEntries(reset = true) {
    if (reset) { state.page = 1; state.entries = []; }

    const params = new URLSearchParams();
    params.set('page', state.page);
    params.set('per_page', 30);
    if (state.filter.startsWith('cat_')) {
      params.set('category_id', state.filter.slice(4));
    } else if (state.filter !== 'all') {
      params.set('source', state.filter);
    }
    if (state.search) params.set('q', state.search);

    const data = await apiGet(`${API.entries}?${params}`);
    if (reset) state.entries = data.entries;
    else state.entries = state.entries.concat(data.entries);
    state.hasMore = data.page < data.pages;

    renderEntries();
    document.getElementById('loadMore').classList.toggle('hidden', !state.hasMore);
    document.getElementById('emptyState').classList.toggle('hidden', state.entries.length > 0);
  }

  function renderEntries() {
    const list = document.getElementById('entryList');
    list.innerHTML = state.entries.map(e => {
      const cat = state.categories.find(c => c.id === e.category_id);
      const icon = cat ? cat.icon : '📦';
      const color = cat ? cat.color : '#616161';
      const catClass = getCatClass(e.category_name);
      const sourceLabel = { manual: '✍️', photo: '📷', screenshot: '🖥️' }[e.source] || '';
      return `
        <div class="ledger-row" data-id="${e.id}">
          <span class="ldate">${e.date.slice(5)}</span>
          <span class="lcat"><span class="cat-pill ${catClass}" style="background:${color}15;color:${color}">${icon} ${e.category_name || '其他'}</span></span>
          <span class="lnote">${e.note || '—'} <span class="source-tag">${sourceLabel}</span></span>
          <span class="lamount">-${e.amount.toFixed(2)}</span>
          <span class="ldel">🗑️</span>
        </div>`;
    }).join('');
  }

  function getCatClass(name) {
    const map = { '餐饮':'food','交通':'transport','购物':'shopping','娱乐':'entertain','学习':'study','医疗':'medical','通讯':'comm' };
    return map[name] || 'other';
  }

  /* ========== 统计 ========== */
  async function loadStats() {
    const s = await apiGet(API.stats);
    document.getElementById('statToday').textContent = `¥${s.today.total.toFixed(2)}`;
    document.getElementById('statWeekBig').textContent = `¥${s.week.total.toFixed(2)}`;
    document.getElementById('statMonth').textContent = `¥${s.month.total.toFixed(2)}`;
    document.getElementById('statWeek').textContent = `¥${s.week.total.toFixed(2)}`;
    document.getElementById('statCount').textContent = s.month.count;

    // Budget
    loadBudgetBar();
    // Charts
    loadDailyChart();
    loadCategoryChart();
  }

  async function loadBudgetBar() {
    try {
      const b = await apiGet(API.budget);
      const pct = Math.min((b.spent / b.budget) * 100, 100);
      document.getElementById('budgetFill').style.width = `${pct}%`;
      document.getElementById('budgetText').textContent = `¥${b.spent.toFixed(2)} / ¥${b.budget.toFixed(2)}`;
    } catch(e) { /* ignore */ }
  }

  async function loadDailyChart() {
    const data = await apiGet(API.daily);
    const el = document.getElementById('dailyChart');
    if (!data.length) { el.innerHTML = '<span style="color:#b0b0c4;">暂无数据</span>'; return; }

    const max = Math.max(...data.map(d => d.total), 1);
    el.innerHTML = '<div style="display:flex;align-items:end;gap:3px;height:160px;width:100%;padding:0 4px;overflow-x:auto;">' +
      data.map(d => {
        const h = (d.total / max) * 140;
        const color = d.total > max * 0.7 ? '#e74c3c' : '#667eea';
        return `<div style="display:flex;flex-direction:column;align-items:center;flex-shrink:0;">
          <div style="height:${h}px;width:16px;background:${color};border-radius:3px 3px 0 0;opacity:0.7;transition:height 0.3s;" title="${d.date}: ¥${d.total.toFixed(2)}"></div>
          <span style="font-size:8px;color:#b0b0c4;margin-top:2px;">${d.date.slice(5)}</span>
        </div>`;
      }).join('') + '</div>';
  }

  async function loadCategoryChart() {
    const data = await apiGet(API.byCategory);
    const el = document.getElementById('categoryChart');
    if (!data.length) { el.innerHTML = '<span style="color:#b0b0c4;">暂无数据</span>'; return; }

    const total = data.reduce((s, d) => s + d.total, 0);
    el.innerHTML = '<div style="display:flex;flex-direction:column;gap:8px;width:100%;padding:4px 0;">' +
      data.map(d => {
        const pct = total > 0 ? (d.total / total * 100) : 0;
        return `<div style="display:flex;align-items:center;gap:8px;">
          <span style="width:50px;font-size:11px;color:#5a5a6e;text-align:right;">${d.icon || '📦'}</span>
          <div style="flex:1;height:16px;background:rgba(0,0,0,0.04);border-radius:8px;overflow:hidden;">
            <div style="height:100%;width:${pct}%;background:${d.color};border-radius:8px;opacity:0.6;transition:width 0.5s;"></div>
          </div>
          <span style="width:50px;font-size:10px;color:#b0b0c4;">${pct.toFixed(1)}%</span>
          <span style="width:60px;font-size:11px;font-weight:600;text-align:right;color:#1e1e2e;">¥${d.total.toFixed(2)}</span>
        </div>`;
      }).join('') + '</div>';
  }

  /* ========== 预算 ========== */
  async function loadBudgetPage() {
    try {
      const b = await apiGet(API.budget);
      document.getElementById('budgetMonth').textContent = b.month;
      document.getElementById('budgetSpent').textContent = `¥${b.spent.toFixed(2)}`;
      document.getElementById('budgetTotal').textContent = `¥${b.budget.toFixed(2)}`;
      document.getElementById('budgetRemaining').textContent = `¥${b.remaining.toFixed(2)}`;
      const pct = Math.min((b.spent / b.budget) * 100, 100);
      document.getElementById('budgetBigFill').style.width = `${pct}%`;
    } catch(e) { /* ignore */ }
  }

  /* ========== 刷新所有 ========== */
  async function refreshAll() {
    await Promise.all([
      loadEntries(true),
      loadStats(),
      loadBudgetPage(),
    ]);
  }

  /* ========== 事件绑定 ========== */
  function setupEventListeners() {
    // 页面切换
    document.querySelectorAll('.nav-item').forEach(item => {
      item.addEventListener('click', () => {
        document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
        item.classList.add('active');
        document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
        document.getElementById(`page${capitalize(item.dataset.page)}`).classList.add('active');
      });
    });

    // 侧栏筛选
    document.querySelectorAll('.sidebar-item[data-filter]').forEach(item => {
      item.addEventListener('click', () => {
        document.querySelectorAll('.sidebar-item[data-filter]').forEach(n => n.classList.remove('active'));
        item.classList.add('active');
        state.filter = item.dataset.filter;
        loadEntries(true);
      });
    });

    // 侧栏分类筛选
    document.getElementById('categoryList').addEventListener('click', (e) => {
      const item = e.target.closest('.sidebar-item');
      if (!item || !item.dataset.catId) return;
      document.querySelectorAll('#categoryList .sidebar-item').forEach(n => n.classList.remove('active'));
      item.classList.add('active');
      state.filter = `cat_${item.dataset.catId}`;
      loadEntries(true);
    });

    // 删除账目
    document.getElementById('entryList').addEventListener('click', (e) => {
      const del = e.target.closest('.ldel');
      if (!del) return;
      const row = del.closest('.ledger-row');
      const id = parseInt(row.dataset.id);
      if (!confirm('确定删除这笔账目吗？')) return;
      apiDelete(`${API.entries}/${id}`)
        .then(() => {
          row.remove();
          loadStats();
        })
        .catch(err => alert('删除失败: ' + err.message));
    });

    // 搜索
    let searchTimer;
    document.getElementById('searchInput').addEventListener('input', () => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => {
        state.search = document.getElementById('searchInput').value;
        loadEntries(true);
      }, 300);
    });

    // 手工记账
    document.getElementById('btnManual').addEventListener('click', openManualModal);
    document.getElementById('modalClose').addEventListener('click', closeModal);
    document.getElementById('formCancel').addEventListener('click', closeModal);
    document.getElementById('modalOverlay').addEventListener('click', (e) => {
      if (e.target === e.currentTarget) closeModal();
    });
    document.getElementById('formSubmit').addEventListener('click', submitManualEntry);

    // 拍照
    document.getElementById('btnPhoto').addEventListener('click', () => {
      document.getElementById('photoInput').click();
    });
    document.getElementById('photoInput').addEventListener('change', handlePhotoUpload);

    // 截图
    document.getElementById('btnScreenshot').addEventListener('click', startScreenshot);

    // 键盘快捷键
    document.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.shiftKey && (e.key === 'V' || e.key === 'v')) {
        e.preventDefault();
        startScreenshot();
      }
    });

    // 加载更多
    document.getElementById('btnLoadMore').addEventListener('click', () => {
      state.page++;
      loadEntries(false);
    });

    // OCR
    document.getElementById('ocrConfirm').addEventListener('click', confirmOcr);
    document.getElementById('ocrCancel').addEventListener('click', cancelOcr);

    // 预算
    document.getElementById('btnSetBudget').addEventListener('click', setBudget);

    // 回车提交
    document.getElementById('formAmount').addEventListener('keydown', (e) => {
      if (e.key === 'Enter') submitManualEntry();
    });
  }

  function capitalize(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

  /* ========== 手工记账弹窗 ========== */
  function openManualModal() {
    document.getElementById('formDate').value = todayStr();
    document.getElementById('formAmount').value = '';
    document.getElementById('formNote').value = '';
    if (state.categories.length) {
      document.getElementById('formCategory').value = state.categories[0].id;
    }
    document.getElementById('modalOverlay').classList.remove('hidden');
    document.getElementById('formAmount').focus();
  }

  function closeModal() {
    document.getElementById('modalOverlay').classList.add('hidden');
  }

  async function submitManualEntry() {
    const amount = parseFloat(document.getElementById('formAmount').value);
    if (!amount || amount <= 0) { alert('请输入有效金额'); return; }

    const data = {
      amount: amount,
      category_id: parseInt(document.getElementById('formCategory').value),
      note: document.getElementById('formNote').value,
      date: document.getElementById('formDate').value || todayStr(),
      source: 'manual',
    };

    try {
      await apiPost(API.entries, data);
      closeModal();
      await refreshAll();
    } catch(e) {
      alert('保存失败: ' + e.message);
    }
  }

  /* ========== OCR ========== */
  function showOcrCard(result) {
    state.currentOcr = result;
    const items = result.items || [];
    const container = document.getElementById('ocrItems');
    container.innerHTML = '';

    document.getElementById('ocrCardTitle').textContent =
      `OCR 识别到 ${result.count || items.length} 笔交易`;

    // 渲染每笔交易
    items.forEach((item, i) => {
      const row = document.createElement('div');
      row.className = 'ocr-item';

      // 序号
      const idx = document.createElement('span');
      idx.className = 'oi-idx';
      idx.textContent = `#${i + 1}`;
      idx.style.cssText = 'font-size:11px;color:#b0b0c4;width:20px;flex-shrink:0;';

      // 品名（可编辑）
      const nameInput = document.createElement('input');
      nameInput.className = 'oi-name';
      nameInput.type = 'text';
      nameInput.value = item.name || '';
      nameInput.placeholder = '品名';

      // 金额（可编辑）
      const amountInput = document.createElement('input');
      amountInput.className = 'oi-amount';
      amountInput.type = 'text';
      amountInput.value = item.amount ? item.amount.toFixed(2) : '0.00';
      amountInput.placeholder = '0.00';

      // 分类
      const catSelect = document.createElement('select');
      catSelect.className = 'oi-cat';
      catSelect.dataset.catId = item.category_id || 8;

      row.appendChild(idx);
      row.appendChild(nameInput);
      row.appendChild(amountInput);
      row.appendChild(catSelect);
      container.appendChild(row);
    });

    // 加载分类下拉（复用）
    loadOcrCategories();

    document.getElementById('ocrCard').classList.remove('hidden');
  }

  function loadOcrCategories() {
    const selects = document.querySelectorAll('.oi-cat');
    if (!selects.length) return;
    fetch(API.entries + '/categories')
      .then(r => r.json())
      .then(cats => {
        selects.forEach(sel => {
          const currentId = sel.dataset.catId;
          sel.innerHTML = cats.map(c =>
            `<option value="${c.id}" ${c.id == currentId ? 'selected' : ''}>${c.icon || '📦'} ${c.name}</option>`
          ).join('');
        });
      })
      .catch(() => {});
  }

  function cancelOcr() {
    state.currentOcr = null;
    document.getElementById('ocrCard').classList.add('hidden');
  }

  async function confirmOcr() {
    if (!state.currentOcr) return;
    const items = state.currentOcr.items || [];
    const rows = document.querySelectorAll('.ocr-item');

    if (rows.length === 0) return;

    let success = 0;
    let fail = 0;

    for (let i = 0; i < rows.length; i++) {
      const row = rows[i];
      const name = row.querySelector('.oi-name').value.trim() || items[i]?.name || '未命名';
      const amountText = row.querySelector('.oi-amount').value.trim();
      const amount = parseFloat(amountText) || (items[i]?.amount || 0);
      const categoryId = parseInt(row.querySelector('.oi-cat').value) || 8;

      if (amount <= 0) {
        fail++;
        continue;
      }

      try {
        await apiPost(API.entries, {
          amount: amount,
          category_id: categoryId,
          note: name,
          date: todayStr(),
          source: 'photo',
          image_path: state.currentOcr.image_path,
        });
        success++;
      } catch(e) {
        fail++;
      }
    }

    cancelOcr();
    await refreshAll();

    if (fail === 0) {
      alert(`✅ 成功入账 ${success} 笔`);
    } else {
      alert(`✅ 入账 ${success} 笔，${fail} 笔失败`);
    }
  }

  /* ========== OCR 编辑模式 ========== */
  /* ========== 拍照上传 ========== */
  async function handlePhotoUpload(e) {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    try {
      const btn = document.getElementById('btnPhoto');
      btn.textContent = '⏳ 识别中...';
      btn.disabled = true;

      const result = await fetch(API.ocr + '/recognize', {
        method: 'POST',
        body: formData,
      });
      if (!result.ok) throw new Error('OCR 识别失败');
      const data = await result.json();

      btn.textContent = '📷 拍照';
      btn.disabled = false;
      document.getElementById('photoInput').value = '';

      showOcrCard(data);
    } catch(e) {
      alert('拍照识别失败: ' + e.message);
      document.getElementById('btnPhoto').textContent = '📷 拍照';
      document.getElementById('btnPhoto').disabled = false;
    }
  }

  /* ========== 截图 ========== */
  async function startScreenshot() {
    try {
      // 使用 Screen Capture API
      const stream = await navigator.mediaDevices.getDisplayMedia({
        video: { cursor: 'never' },
        audio: false,
      });

      const video = document.createElement('video');
      video.srcObject = stream;
      await video.play();

      // 取第一帧
      const canvas = document.getElementById('screenshotCanvas');
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(video, 0, 0);

      // 停止屏幕共享
      stream.getTracks().forEach(t => t.stop());

      // 转成 blob 发送
      canvas.toBlob(async (blob) => {
        if (!blob) { alert('截图失败'); return; }

        const formData = new FormData();
        formData.append('file', blob, 'screenshot.png');

        try {
          const btn = document.getElementById('btnScreenshot');
          btn.textContent = '⏳ 识别中...';
          btn.disabled = true;

          const result = await fetch(API.ocr + '/recognize', {
            method: 'POST',
            body: formData,
          });
          if (!result.ok) throw new Error('OCR 识别失败');
          const data = await result.json();

          btn.textContent = '🖥️ 截图';
          btn.disabled = false;

          showOcrCard(data);
        } catch(e) {
          alert('截图识别失败: ' + e.message);
          document.getElementById('btnScreenshot').textContent = '🖥️ 截图';
          document.getElementById('btnScreenshot').disabled = false;
        }
      }, 'image/png');
    } catch(e) {
      // 用户取消或浏览器不支持
      if (e.name !== 'NotAllowedError' && e.name !== 'AbortError') {
        console.error('截图错误:', e);
      }
    }
  }

  /* ========== 预算设置 ========== */
  async function setBudget() {
    const amt = parseFloat(document.getElementById('budgetInput').value);
    if (!amt || amt <= 0) return;
    try {
      await apiPost(API.budget, { amount: amt });
      document.getElementById('budgetInput').value = '';
      await loadBudgetPage();
      await loadBudgetBar();
    } catch(e) {
      alert('设置失败: ' + e.message);
    }
  }

  /* ========== 导出 API ========== */
  window.SuiPai = {
    showOcrCard,
    refreshAll,
    apiPost,
    todayStr,
  };

})();
