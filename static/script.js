const fileInput = document.getElementById('fileInput');
const fileName = document.getElementById('fileName');
const analyzeBtn = document.getElementById('analyzeBtn');
const uploadSection = document.getElementById('uploadSection');
const loading = document.getElementById('loading');
const resultsSection = document.getElementById('resultsSection');

// File selection
fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        fileName.textContent = `Selected: ${file.name}`;
        analyzeBtn.style.display = 'block';
    }
});

// Analyze button
analyzeBtn.addEventListener('click', uploadAndAnalyze);

async function uploadAndAnalyze() {
    const file = fileInput.files[0];
    
    if (!file) {
        alert('Please select a file first!');
        return;
    }
    
    // Show loading
    uploadSection.style.display = 'none';
    loading.style.display = 'block';
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.error) {
            alert('Error: ' + data.error);
            loading.style.display = 'none';
            uploadSection.style.display = 'block';
            return;
        }
        
        // Hide loading, show results
        loading.style.display = 'none';
        resultsSection.style.display = 'block';
        
        // Display results
        displayResults(data);
        
    } catch (error) {
        console.error('Error:', error);
        alert('Failed to analyze file. Please try again.');
        loading.style.display = 'none';
        uploadSection.style.display = 'block';
    }
}

function displayResults(data) {
    // AI Insights
    document.getElementById('aiInsights').textContent = data.insights;
    
    // Basic Info
    displayBasicInfo(data.analysis.basic_info);
    
    // Missing Values
    if (Object.keys(data.analysis.missing_values).length > 0) {
        displayMissingValues(data.analysis.missing_values);
        document.getElementById('missingValuesCard').style.display = 'block';
    }
    
    // Numeric Summary
    if (Object.keys(data.analysis.numeric_summary).length > 0) {
        displayNumericSummary(data.analysis.numeric_summary);
        document.getElementById('numericSummaryCard').style.display = 'block';
    }
    
    // Categorical Summary
    if (Object.keys(data.analysis.categorical_summary).length > 0) {
        displayCategoricalSummary(data.analysis.categorical_summary);
        document.getElementById('categoricalSummaryCard').style.display = 'block';
    }
    
    // Charts
    displayCharts(data.charts);
}

function displayBasicInfo(info) {
    const html = `
        <div class="info-item">
            <strong>Total Rows</strong>
            <span>${info.rows.toLocaleString()}</span>
        </div>
        <div class="info-item">
            <strong>Total Columns</strong>
            <span>${info.columns}</span>
        </div>
        <div class="info-item">
            <strong>Memory Usage</strong>
            <span>${info.memory_usage}</span>
        </div>
    `;
    document.getElementById('basicInfo').innerHTML = html;
}

function displayMissingValues(missing) {
    let html = '';
    for (const [col, data] of Object.entries(missing)) {
        html += `
            <div class="missing-item">
                <strong>${col}</strong>
                <div>
                    <span class="missing-badge">${data.count} missing (${data.percentage.toFixed(2)}%)</span>
                </div>
            </div>
        `;
    }
    document.getElementById('missingValues').innerHTML = html;
}

function displayNumericSummary(summary) {
    let html = '';
    
    for (const [col, stats] of Object.entries(summary)) {
        html += `
            <div class="summary-table">
                <h3>${col}</h3>
                <table>
                    <tr>
                        <th>Statistic</th>
                        <th>Value</th>
                    </tr>
                    <tr>
                        <td>Mean</td>
                        <td>${stats.mean.toFixed(2)}</td>
                    </tr>
                    <tr>
                        <td>Median</td>
                        <td>${stats.median.toFixed(2)}</td>
                    </tr>
                    <tr>
                        <td>Std Dev</td>
                        <td>${stats.std.toFixed(2)}</td>
                    </tr>
                    <tr>
                        <td>Min</td>
                        <td>${stats.min.toFixed(2)}</td>
                    </tr>
                    <tr>
                        <td>25th Percentile</td>
                        <td>${stats.q25.toFixed(2)}</td>
                    </tr>
                    <tr>
                        <td>75th Percentile</td>
                        <td>${stats.q75.toFixed(2)}</td>
                    </tr>
                    <tr>
                        <td>Max</td>
                        <td>${stats.max.toFixed(2)}</td>
                    </tr>
                </table>
            </div>
        `;
    }
    
    document.getElementById('numericSummary').innerHTML = html;
}

function displayCategoricalSummary(summary) {
    let html = '';
    
    for (const [col, data] of Object.entries(summary)) {
        html += `
            <div class="summary-table">
                <h3>${col}</h3>
                <p><strong>Unique Values:</strong> ${data.unique_values}</p>
                <table>
                    <tr>
                        <th>Value</th>
                        <th>Count</th>
                    </tr>
        `;
        
        for (const [value, count] of Object.entries(data.top_values)) {
            html += `
                <tr>
                    <td>${value}</td>
                    <td>${count}</td>
                </tr>
            `;
        }
        
        html += `
                </table>
            </div>
        `;
    }
    
    document.getElementById('categoricalSummary').innerHTML = html;
}

function displayCharts(charts) {
    const chartsContainer = document.getElementById('charts');
    chartsContainer.innerHTML = '';
    
    const chartTitles = {
        'histogram': '📊 Distribution Analysis',
        'barchart': '📈 Category Distribution',
        'boxplot': '📦 Box Plot Analysis',
        'scatter': '🔵 Scatter Plot',
        'heatmap': '🔥 Correlation Heatmap',
        'lineplot': '📉 Trend Analysis'
    };
    
    let chartIndex = 0;
    for (const [chartName, chartJson] of Object.entries(charts)) {
        // Add title
        const titleDiv = document.createElement('h3');
        titleDiv.textContent = chartTitles[chartName] || chartName;
        titleDiv.style.marginBottom = '15px';
        titleDiv.style.color = '#374151';
        chartsContainer.appendChild(titleDiv);
        
        const chartDiv = document.createElement('div');
        chartDiv.className = 'chart-container';
        chartDiv.id = `chart-${chartIndex}`;
        chartDiv.style.width = '100%';
        chartDiv.style.minHeight = '450px';
        chartDiv.style.marginBottom = '40px';
        chartsContainer.appendChild(chartDiv);
        
        try {
            const figure = JSON.parse(chartJson);
            
            // Update layout for better display
            const layout = {
                ...figure.layout,
                autosize: true,
                height: 450,
                margin: { l: 60, r: 40, t: 60, b: 80 },
                paper_bgcolor: 'rgba(0,0,0,0)',
                plot_bgcolor: 'white',
                font: {
                    family: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
                    size: 12
                }
            };
            
            const config = {
                responsive: true,
                displayModeBar: true,
                displaylogo: false,
                modeBarButtonsToRemove: ['lasso2d', 'select2d']
            };
            
            Plotly.newPlot(chartDiv.id, figure.data, layout, config);
        } catch (error) {
            console.error(`Error rendering chart ${chartName}:`, error);
            chartDiv.innerHTML = `<p style="color: red; padding: 20px;">Error rendering ${chartName}: ${error.message}</p>`;
        }
        
        chartIndex++;
    }
}