// curve.js —— 净值/盈亏曲线组件（LightweightCharts 封装）
//
// 为什么要封装：图表库只给"线"，实际使用需要的是
//   · 北京时间（数据是 UTC，库按 UTC 显示，差 8 小时）
//   · 十字光标浮窗显示"时间 + 数值"
//   · 盈亏模式有 0 轴、正负配色
//   · 数据去重/排序（库要求时间严格递增）
// 这些细节每个项目都会重写一遍——这里写一次。
//
// 用法：
//   <script src="https://unpkg.com/lightweight-charts/dist/lightweight-charts.standalone.production.js"></script>
//   <script src="curve.js"></script>
//   <div id="chart" style="height:260px"></div>
//   <script>
//     const chart = Curve.create(document.getElementById('chart'));
//     Curve.setData(chart, [{t: 1700000000000, v: 1.05}, ...], { mode: 'equity' });
//     // 盈亏模式：Curve.setData(chart, points, { mode: 'pnl', baseline: 1.0 });
//   </script>
(function (global) {
  'use strict';

  const BEIJING_OFFSET_HOURS = 8;

  const baseOptions = {
    layout: {
      background: { type: 'solid', color: '#1e222d' },
      textColor: '#8b949e',
      attributionLogo: false,
      fontFamily: '-apple-system,"PingFang SC",sans-serif',
      fontSize: 10,
    },
    grid: { vertLines: { color: '#20242f' }, horzLines: { color: '#20242f' } },
    rightPriceScale: { borderColor: '#2a2e39' },
    timeScale: {
      borderColor: '#2a2e39',
      timeVisible: true,
      secondsVisible: false,
      rightOffset: 3,
    },
    crosshair: {
      mode: 0,
      vertLine: { color: '#758696', labelBackgroundColor: '#2a2e39' },
      horzLine: { color: '#758696', labelBackgroundColor: '#2a2e39' },
    },
    localization: { locale: 'zh-CN' },
  };

  function formatValue(value, opts) {
    const sign = opts.mode === 'pnl' ? (value >= 0 ? '+' : '-') : '';
    const num = Math.abs(value).toLocaleString('zh-CN', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
    return sign + (opts.currency === false ? '' : '$') + num;
  }

  function create(container, options) {
    options = options || {};
    if (!container) throw new Error('Curve.create: container is required');
    container.style.position = 'relative';

    const chart = LightweightCharts.createChart(container, {
      ...baseOptions,
      ...(options.chart || {}),
      autoSize: true,
    });

    const series = chart.addSeries(LightweightCharts.AreaSeries, {
      lineColor: options.color || '#26a69a',
      lineWidth: 2,
      topColor: options.topColor || 'rgba(38,166,154,.28)',
      bottomColor: options.bottomColor || 'rgba(38,166,154,.02)',
      priceLineVisible: false,
      lastValueVisible: true,
      crosshairMarkerVisible: true,
      crosshairMarkerRadius: 4,
      crosshairMarkerBorderColor: '#131722',
      crosshairMarkerBackgroundColor: '#26a69a',
    });

    const tooltip = document.createElement('div');
    tooltip.style.cssText =
      'position:absolute;pointer-events:none;display:none;background:#2a2e39;color:#d1d4dc;' +
      'font:11px/1.5 -apple-system,"PingFang SC",sans-serif;padding:5px 8px;border-radius:4px;' +
      'white-space:nowrap;z-index:5;box-shadow:0 2px 8px rgba(0,0,0,.4)';
    container.appendChild(tooltip);

    chart.__series = series;
    chart.__tooltip = tooltip;
    chart.__zeroLine = null;
    chart.__options = options;
    chart.__offset =
      (options.timezoneOffsetHours !== undefined ? options.timezoneOffsetHours : BEIJING_OFFSET_HOURS) * 3600;

    chart.subscribeCrosshairMove((param) => {
      if (!param || !param.time || !param.point) {
        tooltip.style.display = 'none';
        return;
      }
      const data = param.seriesData && param.seriesData.get(series);
      if (!data || data.value === undefined) {
        tooltip.style.display = 'none';
        return;
      }
      // 数据已按 UTC+offset 平移，用 UTC 取值即为目标时区
      const d = new Date(param.time * 1000);
      const pad = (n) => String(n).padStart(2, '0');
      const label =
        `${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())} ` +
        `${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}`;
      tooltip.textContent = label + '　' + formatValue(data.value, chart.__options);
      tooltip.style.display = 'block';

      let y = param.point.y;
      try {
        const coord = series.priceToCoordinate(data.value);
        if (coord !== null && coord !== undefined) y = coord;
      } catch (e) { /* 不同版本差异，退回鼠标位置 */ }
      const width = tooltip.offsetWidth || 150;
      const height = tooltip.offsetHeight || 24;
      tooltip.style.left = Math.max(0, Math.min(param.point.x + 10, container.clientWidth - width - 4)) + 'px';
      tooltip.style.top = Math.max(0, Math.min(y - height - 6, container.clientHeight - height - 4)) + 'px';
    });

    return chart;
  }

  function setData(chart, points, options) {
    options = options || {};
    if (!chart || !points || points.length < 2) return;
    chart.__options = { ...chart.__options, ...options };
    const offset = chart.__offset;
    const map = new Map();
    for (const p of points) {
      map.set(Math.floor(p.t / 1000) + offset, p.v);
    }
    const values = [...map.entries()]
      .sort((a, b) => a[0] - b[0])
      .map(([time, v]) => ({
        time,
        value: options.mode === 'pnl' ? v - (options.baseline || 0) : v,
      }));

    const first = values[0].value;
    const last = values[values.length - 1].value;
    const up = last >= (options.mode === 'pnl' ? 0 : first);
    chart.__series.applyOptions({
      lineColor: up ? '#26a69a' : '#ef5350',
      topColor: up ? 'rgba(38,166,154,.28)' : 'rgba(239,83,80,.25)',
      bottomColor: up ? 'rgba(38,166,154,.02)' : 'rgba(239,83,80,.02)',
      crosshairMarkerBackgroundColor: up ? '#26a69a' : '#ef5350',
      priceFormat: { type: 'price', precision: 2, minMove: 0.01 },
    });
    chart.__series.setData(values);

    if (chart.__zeroLine) {
      try { chart.__series.removePriceLine(chart.__zeroLine); } catch (e) { /* noop */ }
      chart.__zeroLine = null;
    }
    if (options.mode === 'pnl') {
      chart.__zeroLine = chart.__series.createPriceLine({
        price: 0, color: '#8b949e', lineStyle: 2, lineWidth: 1,
        axisLabelVisible: false, title: '',
      });
    }
    chart.timeScale().fitContent();
  }

  global.Curve = { create, setData };
})(window);
