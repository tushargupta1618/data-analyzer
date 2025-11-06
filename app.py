from flask import Flask, render_template, request, jsonify
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from groq import Groq
import os
from dotenv import load_dotenv
import json

load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Initialize Groq
client = Groq(api_key=os.getenv('GROQ_API_KEY'))

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not file.filename.endswith(('.csv', '.xlsx', '.xls')):
            return jsonify({'error': 'Invalid file type. Please upload CSV or Excel file.'}), 400
        
        # Read file
        if file.filename.endswith('.csv'):
            df = pd.read_csv(file)
        else:
            df = pd.read_excel(file)
        
        # Generate analysis
        analysis = analyze_data(df)
        
        # Generate charts
        charts = generate_charts(df)
        
        # Generate AI insights
        insights = generate_ai_insights(analysis, df)
        
        return jsonify({
            'success': True,
            'analysis': analysis,
            'charts': charts,
            'insights': insights
        })
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return jsonify({'error': str(e)}), 500

def analyze_data(df):
    """Generate statistical analysis of the dataframe"""
    analysis = {
        'basic_info': {
            'rows': int(df.shape[0]),
            'columns': int(df.shape[1]),
            'column_names': df.columns.tolist(),
            'memory_usage': f"{df.memory_usage(deep=True).sum() / 1024:.2f} KB"
        },
        'missing_values': {},
        'data_types': {},
        'numeric_summary': {},
        'categorical_summary': {}
    }
    
    # Missing values
    missing = df.isnull().sum()
    analysis['missing_values'] = {
        col: {
            'count': int(missing[col]),
            'percentage': float(missing[col] / len(df) * 100)
        }
        for col in df.columns if missing[col] > 0
    }
    
    # Data types
    analysis['data_types'] = {col: str(dtype) for col, dtype in df.dtypes.items()}
    
    # Numeric columns analysis
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        analysis['numeric_summary'][col] = {
            'mean': float(df[col].mean()),
            'median': float(df[col].median()),
            'std': float(df[col].std()),
            'min': float(df[col].min()),
            'max': float(df[col].max()),
            'q25': float(df[col].quantile(0.25)),
            'q75': float(df[col].quantile(0.75))
        }
    
    # Categorical columns analysis
    categorical_cols = df.select_dtypes(include=['object']).columns
    for col in categorical_cols[:5]:  # Limit to first 5 categorical columns
        value_counts = df[col].value_counts().head(10)
        analysis['categorical_summary'][col] = {
            'unique_values': int(df[col].nunique()),
            'top_values': {str(k): int(v) for k, v in value_counts.items()}
        }
    
    # Correlation matrix for numeric columns
    if len(numeric_cols) > 1:
        corr_matrix = df[numeric_cols].corr()
        analysis['correlation'] = corr_matrix.to_dict()
    
    return analysis

def generate_charts(df):
    """Generate interactive Plotly charts"""
    charts = {}
    
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
    
    try:
        # 1. Bar chart for categorical data - MOST VISIBLE
        if len(categorical_cols) > 0:
            col = categorical_cols[0]
            value_counts = df[col].value_counts().head(10)
            
            fig = go.Figure(data=[
                go.Bar(
                    x=value_counts.index.tolist(),
                    y=value_counts.values.tolist(),
                    marker_color='#8b5cf6',
                    text=value_counts.values.tolist(),
                    textposition='outside',
                    width=0.6
                )
            ])
            fig.update_layout(
                title=f'<b>Count by {col}</b>',
                xaxis_title=col,
                yaxis_title='Count',
                height=500,
                showlegend=False,
                plot_bgcolor='white',
                font=dict(size=14)
            )
            fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#e5e7eb')
            fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#e5e7eb')
            charts['barchart'] = fig.to_json()
    except Exception as e:
        print(f"Bar chart error: {e}")
    
    try:
        # 2. Scatter plot with LARGE markers and labels
        if len(numeric_cols) >= 2:
            col1, col2 = numeric_cols[0], numeric_cols[1]
            text_col = categorical_cols[0] if categorical_cols else None
            
            fig = go.Figure(data=[
                go.Scatter(
                    x=df[col1],
                    y=df[col2],
                    mode='markers+text',
                    marker=dict(
                        size=25,  # MUCH BIGGER
                        color='#10b981',
                        line=dict(width=3, color='white')
                    ),
                    text=df[text_col] if text_col else [f'Point {i+1}' for i in range(len(df))],
                    textposition='top center',
                    textfont=dict(size=12, color='#111827')
                )
            ])
            fig.update_layout(
                title=f'<b>{col1} vs {col2}</b>',
                xaxis_title=col1,
                yaxis_title=col2,
                height=500,
                showlegend=False,
                plot_bgcolor='white',
                font=dict(size=14)
            )
            fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#e5e7eb')
            fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#e5e7eb')
            charts['scatter'] = fig.to_json()
    except Exception as e:
        print(f"Scatter plot error: {e}")
    
    try:
        # 3. Line chart with LARGE markers
        if len(numeric_cols) >= 1:
            col = numeric_cols[0]
            
            if categorical_cols:
                x_data = df[categorical_cols[0]]
                x_title = categorical_cols[0]
            else:
                x_data = [f'Row {i+1}' for i in range(len(df))]
                x_title = 'Record'
            
            fig = go.Figure(data=[
                go.Scatter(
                    x=x_data,
                    y=df[col],
                    mode='lines+markers+text',
                    line=dict(color='#ef4444', width=4),
                    marker=dict(size=15, color='#ef4444', line=dict(width=2, color='white')),
                    text=df[col],
                    textposition='top center',
                    textfont=dict(size=12, color='#111827')
                )
            ])
            fig.update_layout(
                title=f'<b>{col} Trend</b>',
                xaxis_title=x_title,
                yaxis_title=col,
                height=500,
                showlegend=False,
                plot_bgcolor='white',
                font=dict(size=14)
            )
            fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#e5e7eb')
            fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#e5e7eb')
            charts['lineplot'] = fig.to_json()
    except Exception as e:
        print(f"Line chart error: {e}")
    
    try:
        # 4. Histogram with WIDER bars
        if len(numeric_cols) > 0:
            col = numeric_cols[0]
            
            # Create bins manually for better visibility
            values = df[col].tolist()
            min_val, max_val = min(values), max(values)
            bin_size = (max_val - min_val) / 5 if max_val != min_val else 1
            
            fig = go.Figure(data=[go.Histogram(
                x=df[col],
                nbinsx=5,
                marker_color='#6366f1',
                marker_line_color='white',
                marker_line_width=2
            )])
            fig.update_layout(
                title=f'<b>Distribution of {col}</b>',
                xaxis_title=col,
                yaxis_title='Frequency',
                height=500,
                bargap=0.05,
                showlegend=False,
                plot_bgcolor='white',
                font=dict(size=14)
            )
            fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='#e5e7eb')
            fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#e5e7eb')
            charts['histogram'] = fig.to_json()
    except Exception as e:
        print(f"Histogram error: {e}")
    
    try:
        # 5. Box plot - shows distribution well even with small data
        if len(numeric_cols) >= 1:
            fig = go.Figure()
            
            colors = ['#f59e0b', '#8b5cf6', '#10b981', '#ef4444']
            for idx, col in enumerate(numeric_cols[:4]):
                fig.add_trace(go.Box(
                    y=df[col],
                    name=col,
                    boxmean='sd',
                    marker_color=colors[idx % len(colors)],
                    line=dict(width=2),
                    boxpoints='all',  # Show all data points
                    pointpos=0,
                    jitter=0.3
                ))
            
            fig.update_layout(
                title='<b>Box Plot Distribution</b>',
                yaxis_title='Value',
                height=500,
                plot_bgcolor='white',
                font=dict(size=14)
            )
            fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='#e5e7eb')
            charts['boxplot'] = fig.to_json()
    except Exception as e:
        print(f"Box plot error: {e}")
    
    print(f"Total charts created: {len(charts)}")
    return charts

def generate_ai_insights(analysis, df):
    """Generate AI insights using Groq"""
    try:
        # Prepare summary for AI
        summary = f"""
Dataset Analysis Summary:
- Total Rows: {analysis['basic_info']['rows']}
- Total Columns: {analysis['basic_info']['columns']}
- Columns: {', '.join(analysis['basic_info']['column_names'][:10])}

Missing Values: {len(analysis['missing_values'])} columns have missing data

Numeric Columns Summary:
{json.dumps(analysis['numeric_summary'], indent=2)[:500]}

Categorical Columns:
{json.dumps(analysis['categorical_summary'], indent=2)[:500]}
"""
        
        # Call Groq API
        response = client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": "You are a data analyst. Provide clear, actionable insights about the dataset. Focus on patterns, anomalies, and recommendations. Keep it concise and professional."
                },
                {
                    "role": "user",
                    "content": f"Analyze this dataset and provide 3-5 key insights:\n\n{summary}"
                }
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            max_tokens=300
        )
        
        insights = response.choices[0].message.content
        return insights
        
    except Exception as e:
        print(f"AI Insight Error: {str(e)}")
        return "AI insights generation failed. Please check your API key."

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)