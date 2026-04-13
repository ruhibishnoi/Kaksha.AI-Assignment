import React, { useMemo, useState } from 'react';

function gaussian(x, mu, sigma) {
  const coeff = 1 / (sigma * Math.sqrt(2 * Math.PI));
  const exponent = -0.5 * ((x - mu) / sigma) ** 2;
  return coeff * Math.exp(exponent);
}

export default function ExplorablePage() {
  const [mu, setMu] = useState(0);
  const [sigma, setSigma] = useState(1);

  const points = useMemo(() => {
    const rows = [];
    for (let x = -4; x <= 4; x += 0.1) {
      rows.push({ x, y: gaussian(x, mu, sigma) });
    }
    return rows;
  }, [mu, sigma]);

  const polyline = useMemo(() => {
    return points
      .map((p) => {
        const px = ((p.x + 4) / 8) * 560 + 20;
        const py = 260 - p.y * 240;
        return `${px},${py}`;
      })
      .join(' ');
  }, [points]);

  return (
    <main className="page">
      <div className="card">
        <h2>Explorable Explanation: Normal Distribution</h2>
        <p>
          Adjust the mean and standard deviation to see how the bell curve moves and spreads out.
          This helps students build intuition for center and variability instead of memorizing the formula.
        </p>

        <div className="slider-grid">
          <label>
            Mean (μ): {mu.toFixed(1)}
            <input type="range" min="-2" max="2" step="0.1" value={mu} onChange={(e) => setMu(Number(e.target.value))} />
          </label>
          <label>
            Standard deviation (σ): {sigma.toFixed(1)}
            <input type="range" min="0.5" max="2.5" step="0.1" value={sigma} onChange={(e) => setSigma(Number(e.target.value))} />
          </label>
        </div>

        <svg width="600" height="280" viewBox="0 0 600 280" className="chart">
          <line x1="20" y1="260" x2="580" y2="260" stroke="currentColor" />
          <line x1="300" y1="20" x2="300" y2="260" stroke="currentColor" opacity="0.25" />
          <polyline fill="none" stroke="currentColor" strokeWidth="3" points={polyline} />
        </svg>
      </div>
    </main>
  );
}
