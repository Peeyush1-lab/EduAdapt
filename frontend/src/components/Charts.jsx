import Plot from "react-plotly.js/factory";
import Plotly from "plotly.js-basic-dist-min";
import { createElement } from "react";

const PlotlyChart = Plot.default ? Plot.default(Plotly) : Plot(Plotly);

const layoutBase = {
  margin: { t: 30, r: 16, b: 50, l: 48 },
  font: { family: "Inter, system-ui, sans-serif", size: 12, color: "#334155" },
  paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
  yaxis: { range: [0, 100], title: "%", gridcolor: "#e2e8f0" },
  xaxis: { automargin: true },
};

export function BarChart({ labels, values, title, color = "#4f46e5", height = 300 }) {
  return createElement(PlotlyChart, {
    data: [{ type: "bar", x: labels, y: values, marker: { color }, hovertemplate: "%{x}: %{y:.1f}%<extra></extra>" }],
    layout: { ...layoutBase, title: { text: title, font: { size: 14 } }, height },
    config: { displayModeBar: false, responsive: true }, style: { width: "100%" }, useResizeHandler: true,
  });
}

export function LineChart({ labels, values, title, height = 300 }) {
  return createElement(PlotlyChart, {
    data: [{ type: "scatter", mode: "lines+markers", x: labels, y: values, line: { color: "#4f46e5", width: 3 },
             hovertemplate: "%{x}: %{y:.1f}%<extra></extra>" }],
    layout: { ...layoutBase, title: { text: title, font: { size: 14 } }, height },
    config: { displayModeBar: false, responsive: true }, style: { width: "100%" }, useResizeHandler: true,
  });
}
