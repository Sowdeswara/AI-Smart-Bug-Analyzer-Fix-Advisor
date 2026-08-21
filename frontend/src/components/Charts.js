import React, { useState } from 'react';

// Common Chart Colors
const COLORS = {
  critical: "#ef4444",
  major: "#f59e0b",
  minor: "#eab308",
  low: "#10b981",
  unknown: "#94a3b8",
  duplicate: "#f43f5e",
  potential: "#a855f7",
  unique: "#3b82f6",
  defaultBar: "#3b82f6",
  gridLine: "#f1f5f9",
  textPrimary: "#0f172a",
  textSecondary: "#64748b",
  paretoLine: "#2563eb"
};

const PALETTE = [
  "#3b82f6", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6",
  "#0ea5e9", "#f43f5e", "#84cc16", "#06b6d4", "#d946ef"
];

// Tooltip Component
const Tooltip = ({ visible, x, y, content }) => {
  if (!visible) return null;
  return (
    <div className="chart-tooltip" style={{ left: x, top: y }}>
      {content}
    </div>
  );
};

// SVG Empty State
const EmptyChartState = ({ title }) => (
  <div className="card chart-card" style={{ padding: "20px", display: "flex", flexDirection: "column", height: "100%", minHeight: "250px" }}>
    <h3 className="card-title" style={{ margin: "0 0 16px 0", borderBottom: "1px solid #f1f5f9", paddingBottom: "12px", fontSize: "1.1rem" }}>{title}</h3>
    <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", color: COLORS.textSecondary, fontSize: "0.85rem" }}>
      No data available
    </div>
  </div>
);

// Truncate Helper
const truncate = (str, n) => (str.length > n ? str.substr(0, n - 1) + '...' : str);

// 1. Radial Progress SVG
export const RadialProgressSVG = ({ value, total, label }) => {
  const percentage = total > 0 ? (value / total) * 100 : 0;
  const radius = 36;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (percentage / 100) * circumference;

  return (
    <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
      <svg width="80" height="80" viewBox="0 0 80 80">
        <circle cx="40" cy="40" r={radius} fill="none" stroke="#e2e8f0" strokeWidth="6" />
        <circle 
          cx="40" cy="40" r={radius} 
          fill="none" 
          stroke={COLORS.low} 
          strokeWidth="6" 
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          style={{ transform: "rotate(-90deg)", transformOrigin: "50% 50%", transition: "stroke-dashoffset 0.5s ease-in-out" }}
        />
      </svg>
      <div>
        <div style={{ fontSize: "2rem", color: COLORS.textPrimary, fontWeight: 700, fontFamily: "monospace", lineHeight: 1 }}>
          {value}<span style={{ fontSize: "1.2rem", color: COLORS.textSecondary }}> / {total}</span>
        </div>
        <div style={{ fontSize: "0.85rem", color: COLORS.textSecondary, fontWeight: 600, textTransform: "uppercase", marginTop: "4px" }}>
          {label}
        </div>
      </div>
    </div>
  );
};

// 2. Donut Chart SVG
export const DonutChart = ({ data, totalLabel, title }) => {
  const [tooltip, setTooltip] = useState({ visible: false, x: 0, y: 0, content: null });
  const total = data.reduce((sum, item) => sum + item.value, 0);
  
  if (total === 0) return <EmptyChartState title={title} />;

  let cumulativePercent = 0;
  
  const getCoordinatesForPercent = (percent) => {
    const x = Math.cos(2 * Math.PI * percent);
    const y = Math.sin(2 * Math.PI * percent);
    return [x, y];
  };

  const handleMouseMove = (e, item, percentage) => {
    setTooltip({
      visible: true,
      x: e.clientX,
      y: e.clientY - 40,
      content: (
        <div>
          <div style={{ fontWeight: 600 }}>{item.label}</div>
          <div>{item.value} ({Math.round(percentage)}%)</div>
        </div>
      )
    });
  };

  const handleMouseLeave = () => setTooltip({ visible: false, x: 0, y: 0, content: null });

  return (
    <div className="card chart-card" style={{ padding: "20px", display: "flex", flexDirection: "column", height: "100%" }}>
      <h3 className="card-title" style={{ margin: "0 0 16px 0", borderBottom: "1px solid #f1f5f9", paddingBottom: "12px", fontSize: "1.1rem" }}>{title}</h3>
      <div className="chart-layout-row">
        <div className="donut-svg-wrapper">
          <svg viewBox="-1.2 -1.2 2.4 2.4" style={{ transform: "rotate(-90deg)", width: "100%", height: "100%", overflow: "visible" }}>
            {data.map((item, index) => {
              if (item.value === 0) return null;
              const percent = item.value / total;
              
              if (percent === 1) {
                return (
                  <circle
                    key={index}
                    cx="0" cy="0" r="0.8"
                    fill="transparent"
                    stroke={item.color}
                    strokeWidth="0.4"
                    onMouseMove={(e) => handleMouseMove(e, item, 100)}
                    onMouseLeave={handleMouseLeave}
                    className="chart-interactive-element"
                  />
                );
              }

              const [startX, startY] = getCoordinatesForPercent(cumulativePercent);
              cumulativePercent += percent;
              const [endX, endY] = getCoordinatesForPercent(cumulativePercent);
              const largeArcFlag = percent > 0.5 ? 1 : 0;
              const pathData = [
                `M ${startX * 0.8} ${startY * 0.8}`,
                `A 0.8 0.8 0 ${largeArcFlag} 1 ${endX * 0.8} ${endY * 0.8}`
              ].join(' ');

              return (
                <path
                  key={index}
                  d={pathData}
                  fill="none"
                  stroke={item.color}
                  strokeWidth="0.4"
                  onMouseMove={(e) => handleMouseMove(e, item, percent * 100)}
                  onMouseLeave={handleMouseLeave}
                  className="chart-interactive-element"
                />
              );
            })}
          </svg>
          <div className="donut-center-text">
            <span style={{ fontSize: "1.75rem", fontWeight: 700, color: COLORS.textPrimary }}>{total}</span>
            <span style={{ fontSize: "0.7rem", color: COLORS.textSecondary, textTransform: "uppercase", letterSpacing: "0.5px" }}>{totalLabel}</span>
          </div>
        </div>
        
        {/* Legend */}
        <div className="chart-legend">
          {data.map((item, index) => {
            if (item.value === 0) return null;
            const percentage = Math.round((item.value / total) * 100);
            return (
              <div key={index} className="legend-item" onMouseMove={(e) => handleMouseMove(e, item, percentage)} onMouseLeave={handleMouseLeave}>
                <span className="legend-swatch" style={{ backgroundColor: item.color }}></span>
                <span className="legend-label">{item.label}</span>
                <span className="legend-value">{item.value} ({percentage}%)</span>
              </div>
            );
          })}
        </div>
      </div>
      <Tooltip {...tooltip} />
    </div>
  );
};

// 3. Vertical Column Chart SVG
export const VerticalColumnChartSVG = ({ data, title }) => {
  const [tooltip, setTooltip] = useState({ visible: false, x: 0, y: 0, content: null });
  const total = data.reduce((sum, item) => sum + item.value, 0);
  
  if (total === 0) return <EmptyChartState title={title} />;

  const maxVal = Math.max(...data.map(d => d.value)) || 1;
  
  const handleMouseMove = (e, item, percentage) => {
    setTooltip({ visible: true, x: e.clientX, y: e.clientY - 40, content: <div><div style={{ fontWeight: 600 }}>{item.label}</div><div>{item.value} ({percentage}%)</div></div> });
  };
  const handleMouseLeave = () => setTooltip({ visible: false, x: 0, y: 0, content: null });

  return (
    <div className="card chart-card" style={{ padding: "20px", display: "flex", flexDirection: "column", height: "100%" }}>
      <h3 className="card-title" style={{ margin: "0 0 16px 0", borderBottom: "1px solid #f1f5f9", paddingBottom: "12px", fontSize: "1.1rem" }}>{title}</h3>
      <div style={{ width: "100%", flex: 1, position: "relative" }}>
        <svg viewBox="0 0 400 250" style={{ width: "100%", height: "100%", overflow: "visible" }} preserveAspectRatio="xMidYMid meet">
          {/* Grid Lines */}
          {[0, 0.25, 0.5, 0.75, 1].map(tick => {
             const y = 200 - (tick * 160);
             return (
               <g key={tick}>
                 <line x1="30" y1={y} x2="380" y2={y} stroke={COLORS.gridLine} strokeDasharray="4 4" />
                 <text x="25" y={y} dy="4" fill={COLORS.textSecondary} fontSize="10" textAnchor="end">{Math.round(tick * maxVal)}</text>
               </g>
             );
          })}
          
          {/* Columns */}
          {data.map((item, index) => {
            const barHeight = (item.value / maxVal) * 160;
            const y = 200 - barHeight;
            const x = 50 + index * (330 / data.length);
            const percentage = total > 0 ? Math.round((item.value / total) * 100) : 0;
            const barWidth = Math.min(40, (330 / data.length) - 10);
            
            return (
              <g key={index} className="chart-interactive-element" onMouseMove={(e) => handleMouseMove(e, item, percentage)} onMouseLeave={handleMouseLeave}>
                {/* Column */}
                <rect x={x} y={y} width={barWidth} height={barHeight} fill={item.color || COLORS.defaultBar} rx="3" />
                {/* Value Label above bar */}
                <text x={x + barWidth/2} y={y - 8} textAnchor="middle" fill={COLORS.textPrimary} fontSize="12" fontWeight="600">{item.value}</text>
                {/* X-Axis Label */}
                <text x={x + barWidth/2} y="220" textAnchor="middle" fill={COLORS.textSecondary} fontSize="12" fontWeight="500">{item.label}</text>
              </g>
            );
          })}
        </svg>
      </div>
      <Tooltip {...tooltip} />
    </div>
  );
};

// 4. Treemap SVG
export const TreemapSVG = ({ data, title }) => {
  const [tooltip, setTooltip] = useState({ visible: false, x: 0, y: 0, content: null });
  const total = data.reduce((sum, item) => sum + item.value, 0);
  
  if (total === 0) return <EmptyChartState title={title} />;

  // Slice-and-dice treemap algorithm
  let remaining = total;
  let currentX = 0;
  let currentY = 0;
  let currentW = 400;
  let currentH = 250;
  
  const nodes = data.map((d, i) => {
    const ratio = d.value / remaining;
    let nodeW, nodeH, nodeX = currentX, nodeY = currentY;
    
    if (currentW > currentH) {
      nodeW = currentW * ratio;
      nodeH = currentH;
      currentX += nodeW;
      currentW -= nodeW;
    } else {
      nodeW = currentW;
      nodeH = currentH * ratio;
      currentY += nodeH;
      currentH -= nodeH;
    }
    remaining -= d.value;
    
    return {
      ...d,
      x: nodeX,
      y: nodeY,
      width: nodeW,
      height: nodeH,
      color: d.color || PALETTE[i % PALETTE.length]
    };
  });

  const handleMouseMove = (e, item) => {
    const percentage = total > 0 ? Math.round((item.value / total) * 100) : 0;
    setTooltip({ visible: true, x: e.clientX, y: e.clientY - 40, content: <div><div style={{ fontWeight: 600 }}>{item.label}</div><div>{item.value} ({percentage}%)</div></div> });
  };
  const handleMouseLeave = () => setTooltip({ visible: false, x: 0, y: 0, content: null });

  return (
    <div className="card chart-card" style={{ padding: "20px", display: "flex", flexDirection: "column", height: "100%" }}>
      <h3 className="card-title" style={{ margin: "0 0 16px 0", borderBottom: "1px solid #f1f5f9", paddingBottom: "12px", fontSize: "1.1rem" }}>{title}</h3>
      <div style={{ width: "100%", flex: 1, position: "relative" }}>
        <svg viewBox="0 0 400 250" style={{ width: "100%", height: "100%", overflow: "hidden", borderRadius: "6px" }} preserveAspectRatio="xMidYMid slice">
          {nodes.map((node, index) => (
            <g key={index} className="chart-interactive-element" onMouseMove={(e) => handleMouseMove(e, node)} onMouseLeave={handleMouseLeave}>
              <rect x={node.x} y={node.y} width={node.width} height={node.height} fill={node.color} stroke="#ffffff" strokeWidth="2" />
              {/* Only render text if the rectangle is large enough */}
              {node.width > 50 && node.height > 30 && (
                <text x={node.x + 8} y={node.y + 20} fill="#ffffff" fontSize="12" fontWeight="600" style={{ pointerEvents: 'none' }}>
                  {truncate(node.label, Math.floor(node.width / 8))}
                </text>
              )}
              {node.width > 50 && node.height > 45 && (
                <text x={node.x + 8} y={node.y + 36} fill="rgba(255,255,255,0.9)" fontSize="11" fontWeight="500" style={{ pointerEvents: 'none' }}>
                  {node.value}
                </text>
              )}
            </g>
          ))}
        </svg>
      </div>
      <Tooltip {...tooltip} />
    </div>
  );
};

// 5. Pareto Chart SVG
export const ParetoChartSVG = ({ data, title }) => {
  const [tooltip, setTooltip] = useState({ visible: false, x: 0, y: 0, content: null });
  const total = data.reduce((sum, item) => sum + item.value, 0);
  
  if (total === 0) return <EmptyChartState title={title} />;

  const maxVal = data[0].value || 1; // Assuming data is sorted descending
  let cumulative = 0;
  
  const nodes = data.map(d => {
    cumulative += d.value;
    return { ...d, cumulativePercent: (cumulative / total) * 100 };
  });

  const handleMouseMove = (e, item) => {
    const percentage = Math.round((item.value / total) * 100);
    const cumPercentage = Math.round(item.cumulativePercent);
    setTooltip({ 
      visible: true, 
      x: e.clientX, 
      y: e.clientY - 40, 
      content: <div>
        <div style={{ fontWeight: 600 }}>{item.label}</div>
        <div>Count: {item.value} ({percentage}%)</div>
        <div>Cumulative: {cumPercentage}%</div>
      </div> 
    });
  };
  const handleMouseLeave = () => setTooltip({ visible: false, x: 0, y: 0, content: null });

  // Generate path data for the cumulative line
  const linePoints = nodes.map((node, i) => {
    const x = 40 + i * (320 / data.length) + (320 / data.length) / 2;
    const y = 200 - (node.cumulativePercent / 100) * 160;
    return `${i === 0 ? 'M' : 'L'} ${x} ${y}`;
  }).join(' ');

  return (
    <div className="card chart-card" style={{ padding: "20px", display: "flex", flexDirection: "column", height: "100%" }}>
      <h3 className="card-title" style={{ margin: "0 0 16px 0", borderBottom: "1px solid #f1f5f9", paddingBottom: "12px", fontSize: "1.1rem" }}>{title}</h3>
      <div style={{ width: "100%", flex: 1, position: "relative" }}>
        <svg viewBox="0 0 400 250" style={{ width: "100%", height: "100%", overflow: "visible" }} preserveAspectRatio="xMidYMid meet">
          {/* Grid Lines */}
          {[0, 0.25, 0.5, 0.75, 1].map(tick => {
             const y = 200 - (tick * 160);
             return (
               <g key={tick}>
                 <line x1="30" y1={y} x2="370" y2={y} stroke={COLORS.gridLine} strokeDasharray="4 4" />
                 {/* Left Y-axis (Counts) */}
                 <text x="25" y={y} dy="4" fill={COLORS.textSecondary} fontSize="10" textAnchor="end">{Math.round(tick * maxVal)}</text>
                 {/* Right Y-axis (Percentage) */}
                 <text x="375" y={y} dy="4" fill={COLORS.paretoLine} fontSize="10" textAnchor="start">{Math.round(tick * 100)}%</text>
               </g>
             );
          })}
          
          {/* Bars */}
          {nodes.map((item, index) => {
            const barHeight = (item.value / maxVal) * 160;
            const y = 200 - barHeight;
            const barWidth = Math.min(30, (320 / data.length) - 8);
            const x = 40 + index * (320 / data.length) + ((320 / data.length) / 2) - barWidth / 2;
            
            return (
              <g key={`bar-${index}`} className="chart-interactive-element" onMouseMove={(e) => handleMouseMove(e, item)} onMouseLeave={handleMouseLeave}>
                <rect x={x} y={y} width={barWidth} height={barHeight} fill={item.color || COLORS.defaultBar} rx="2" />
                <text x={x + barWidth/2} y={y - 6} textAnchor="middle" fill={COLORS.textPrimary} fontSize="11" fontWeight="600">{item.value}</text>
                <text x={x + barWidth/2} y="220" textAnchor="middle" fill={COLORS.textSecondary} fontSize="11" fontWeight="500">{truncate(item.label, 8)}</text>
              </g>
            );
          })}
          
          {/* Cumulative Line */}
          <path d={linePoints} fill="none" stroke={COLORS.paretoLine} strokeWidth="2" style={{ pointerEvents: 'none' }} />
          
          {/* Line Dots */}
          {nodes.map((item, index) => {
            const cx = 40 + index * (320 / data.length) + (320 / data.length) / 2;
            const cy = 200 - (item.cumulativePercent / 100) * 160;
            return (
              <circle 
                key={`dot-${index}`} 
                cx={cx} cy={cy} r="4" 
                fill="#ffffff" stroke={COLORS.paretoLine} strokeWidth="2" 
                className="chart-interactive-element"
                onMouseMove={(e) => handleMouseMove(e, item)} 
                onMouseLeave={handleMouseLeave}
              />
            );
          })}
        </svg>
      </div>
      <Tooltip {...tooltip} />
    </div>
  );
};

// 6. Horizontal Bar Chart SVG (For Exceptions)
export const HorizontalBarChartSVG = ({ data, title, isMonospace = false }) => {
  const [tooltip, setTooltip] = useState({ visible: false, x: 0, y: 0, content: null });
  const total = data.reduce((sum, item) => sum + item.value, 0);
  
  if (total === 0) return <EmptyChartState title={title} />;

  const maxVal = Math.max(...data.map(d => d.value)) || 1;
  const rowHeight = 40;
  const svgHeight = data.length * rowHeight + 40;
  
  const handleMouseMove = (e, item, percentage) => {
    setTooltip({ visible: true, x: e.clientX, y: e.clientY - 40, content: <div><div style={{ fontWeight: 600 }}>{item.label}</div><div>{item.value} ({percentage}%)</div></div> });
  };
  const handleMouseLeave = () => setTooltip({ visible: false, x: 0, y: 0, content: null });

  return (
    <div className="card chart-card" style={{ padding: "20px", display: "flex", flexDirection: "column", height: "100%" }}>
      <h3 className="card-title" style={{ margin: "0 0 16px 0", borderBottom: "1px solid #f1f5f9", paddingBottom: "12px", fontSize: "1.1rem" }}>{title}</h3>
      <div style={{ width: "100%", flex: 1, overflowX: "auto" }}>
        <svg viewBox={`0 0 600 ${svgHeight}`} style={{ width: "100%", height: "100%", minWidth: "400px", overflow: "visible" }} preserveAspectRatio="xMidYMid meet">
          {/* Grid Lines */}
          {[0.25, 0.5, 0.75, 1].map(tick => {
             const x = 250 + (tick * 280);
             return (
               <g key={tick}>
                 <line x1={x} y1="20" x2={x} y2={svgHeight - 20} stroke={COLORS.gridLine} strokeDasharray="4 4" />
                 <text x={x} y="15" fill={COLORS.textSecondary} fontSize="10" textAnchor="middle">{Math.round(tick * maxVal)}</text>
               </g>
             );
          })}
          
          {data.map((item, index) => {
            const y = 30 + index * rowHeight;
            const width = (item.value / maxVal) * 280;
            const percentage = total > 0 ? Math.round((item.value / total) * 100) : 0;
            
            return (
              <g key={index} className="chart-interactive-element" onMouseMove={(e) => handleMouseMove(e, item, percentage)} onMouseLeave={handleMouseLeave}>
                {/* Y-Axis Label */}
                <text x="230" y={y + 10} textAnchor="end" fill={COLORS.textSecondary} fontSize="12" fontFamily={isMonospace ? "monospace" : "inherit"} fontWeight="500">{truncate(item.label, 30)}</text>
                {/* Bar */}
                <rect x="250" y={y} width={width} height="20" fill={item.color || COLORS.defaultBar} rx="2" />
                {/* Value Label */}
                <text x={250 + width + 8} y={y + 14} fill={COLORS.textPrimary} fontSize="12" fontWeight="600">{item.value}</text>
              </g>
            );
          })}
        </svg>
      </div>
      <Tooltip {...tooltip} />
    </div>
  );
};


// --- Specific Chart Wrappers ---

export const renderSeverityDonut = (distObj) => {
  if (!distObj) return null;
  const severityMap = {
    critical: { labels: ["critical", "blocker", "s1", "s2"], color: COLORS.critical, sum: 0 },
    major: { labels: ["high", "major", "s3"], color: COLORS.major, sum: 0 },
    minor: { labels: ["medium", "normal", "s4"], color: COLORS.minor, sum: 0 },
    low: { labels: ["low", "trivial", "enhancement", "s5"], color: COLORS.low, sum: 0 }
  };
  
  Object.entries(distObj).forEach(([key, count]) => {
    const lKey = key.toLowerCase();
    if (severityMap.critical.labels.some(l => lKey.includes(l))) severityMap.critical.sum += count;
    else if (severityMap.major.labels.some(l => lKey.includes(l))) severityMap.major.sum += count;
    else if (severityMap.minor.labels.some(l => lKey.includes(l))) severityMap.minor.sum += count;
    else severityMap.low.sum += count;
  });

  const data = [
    { label: "Critical", value: severityMap.critical.sum, color: COLORS.critical },
    { label: "Major", value: severityMap.major.sum, color: COLORS.major },
    { label: "Minor", value: severityMap.minor.sum, color: COLORS.minor },
    { label: "Low / Trivial", value: severityMap.low.sum, color: COLORS.low }
  ];

  return <DonutChart data={data} totalLabel="Defects" title="Severity Distribution" />;
};

export const renderDuplicateDonut = (distObj) => {
  if (!distObj) return null;
  const data = [
    { label: "Confirmed Duplicate", value: distObj.confirmed || 0, color: COLORS.duplicate },
    { label: "Potential Duplicate", value: distObj.potential || 0, color: COLORS.potential },
    { label: "Unique Defect", value: distObj.unique || 0, color: COLORS.unique }
  ];
  return <DonutChart data={data} totalLabel="Analyzed" title="Duplicate Classification" />;
};

export const renderPriorityColumn = (distObj) => {
  if (!distObj) return null;
  const orderedData = [];
  ["P1", "P2", "P3", "P4", "P5"].forEach(p => {
    const val = Object.entries(distObj).find(([k]) => k.includes(p))?.[1] || 0;
    let color = COLORS.unique;
    if (p === "P1") color = COLORS.critical;
    if (p === "P2") color = COLORS.major;
    orderedData.push({ label: p, value: val, color });
  });
  return <VerticalColumnChartSVG data={orderedData} title="Priority Distribution" />;
};

export const renderComponentsTreemap = (distObj, limit = undefined) => {
  if (!distObj) return null;
  let sortedEntries = Object.entries(distObj).sort((a, b) => b[1] - a[1]);
  if (limit) sortedEntries = sortedEntries.slice(0, limit);
  const data = sortedEntries.map(([label, value]) => ({ label, value }));
  return <TreemapSVG data={data} title="Top Affected Components" />;
};

export const renderRootCausePareto = (distObj, limit = undefined) => {
  if (!distObj) return null;
  let sortedEntries = Object.entries(distObj).sort((a, b) => b[1] - a[1]);
  if (limit) sortedEntries = sortedEntries.slice(0, limit);
  // Re-map with palette colors
  const data = sortedEntries.map(([label, value], i) => ({ 
    label, 
    value, 
    color: PALETTE[i % PALETTE.length] 
  }));
  return <ParetoChartSVG data={data} title="Root Cause Categories" />;
};

export const renderExceptionsBar = (distObj, limit = undefined) => {
  if (!distObj) return null;
  let sortedEntries = Object.entries(distObj).sort((a, b) => b[1] - a[1]);
  if (limit) sortedEntries = sortedEntries.slice(0, limit);
  const data = sortedEntries.map(([label, value]) => ({ label, value, color: COLORS.critical }));
  return <HorizontalBarChartSVG data={data} title="Top Exception Types" isMonospace={true} />;
};
