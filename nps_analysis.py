#!/usr/bin/env python3
"""
Skill 5.1: NPS 趋势分析

分析用户 NPS 评分趋势、分群差异和驱动因素
"""

import pandas as pd
import numpy as np
import json
import os
from datetime import datetime, timedelta


# ============================================================
# 1. 数据生成
# ============================================================

def generate_sample_data(n_users: int = 3000, output_path: str = "sample_nps_data.csv"):
    """
    生成 NPS 调查数据
    """
    np.random.seed(42)
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 6, 1)

    users = []

    for i in range(n_users):
        user_id = f"user_{i:05d}"
        signup_date = start_date + timedelta(days=np.random.randint(0, 90))
        survey_date = signup_date + timedelta(days=np.random.randint(7, 60))
        if survey_date > end_date:
            survey_date = end_date

        # 用户特征
        primary_scenario = np.random.choice(
            ['coding', 'writing', 'data_analysis', 'general_qa'],
            p=[0.25, 0.30, 0.20, 0.25]
        )
        plan_type = np.random.choice(['free', 'pro', 'enterprise'], p=[0.6, 0.3, 0.1])

        # 使用行为
        sessions = np.random.poisson(5) + 1
        adoption_rate = np.random.beta(2, 2)
        has_hva = 1 if np.random.random() < 0.4 else 0

        # ===== NPS 评分 (0-10) =====
        # 基于用户特征生成合理的 NPS 评分
        nps_base = 5.0
        nps_base += adoption_rate * 4
        if has_hva == 1:
            nps_base += 1
        if plan_type == 'pro':
            nps_base += 0.5
        elif plan_type == 'enterprise':
            nps_base += 1
        if primary_scenario == 'coding':
            nps_base += 0.5
        elif primary_scenario == 'data_analysis':
            nps_base += 1

        nps_score = np.random.normal(nps_base, 1.5)
        nps_score = max(0, min(10, round(nps_score)))

        if nps_score >= 9:
            nps_category = '推荐者'
        elif nps_score >= 7:
            nps_category = '被动者'
        else:
            nps_category = '贬损者'

        users.append({
            'user_id': user_id,
            'signup_date': signup_date.strftime('%Y-%m-%d'),
            'survey_date': survey_date.strftime('%Y-%m-%d'),
            'primary_scenario': primary_scenario,
            'plan_type': plan_type,
            'sessions': sessions,
            'adoption_rate': round(adoption_rate, 2),
            'has_hva': has_hva,
            'nps_score': nps_score,
            'nps_category': nps_category
        })

    df = pd.DataFrame(users)
    df.to_csv(output_path, index=False)
    print(f"✅ Sample data saved to: {output_path}")
    print(f"   Total users: {len(df)}")
    print(f"   Avg NPS: {df['nps_score'].mean():.2f}")
    return df


def load_data(file_path: str = "sample_nps_data.csv"):
    """加载数据，如果文件不存在则生成"""
    if not os.path.exists(file_path):
        print("📊 Generating sample data...")
        generate_sample_data()
    return pd.read_csv(file_path)


# ============================================================
# 2. NPS 分析
# ============================================================

def calculate_nps(df):
    """计算 NPS 指标"""
    total = len(df)

    promoters = df[df['nps_score'] >= 9].shape[0]
    passives = df[(df['nps_score'] >= 7) & (df['nps_score'] <= 8)].shape[0]
    detractors = df[df['nps_score'] <= 6].shape[0]

    pct_promoters = promoters / total * 100
    pct_detractors = detractors / total * 100
    nps = pct_promoters - pct_detractors

    return {
        'total': total,
        'promoters': promoters,
        'passives': passives,
        'detractors': detractors,
        'pct_promoters': pct_promoters,
        'pct_passives': passives / total * 100,
        'pct_detractors': pct_detractors,
        'nps': nps,
        'avg_score': df['nps_score'].mean()
    }


def analyze_by_scenario(df):
    """按场景分析 NPS"""
    results = []
    for scenario in df['primary_scenario'].unique():
        subset = df[df['primary_scenario'] == scenario]
        nps_metrics = calculate_nps(subset)
        results.append({
            'segment': '场景',
            'group': scenario,
            'count': nps_metrics['total'],
            'avg_score': nps_metrics['avg_score'],
            'promoters': nps_metrics['pct_promoters'],
            'detractors': nps_metrics['pct_detractors'],
            'nps': nps_metrics['nps']
        })
    return pd.DataFrame(results)


def analyze_by_plan(df):
    """按计划类型分析 NPS"""
    results = []
    for plan in df['plan_type'].unique():
        subset = df[df['plan_type'] == plan]
        nps_metrics = calculate_nps(subset)
        results.append({
            'segment': '计划类型',
            'group': plan,
            'count': nps_metrics['total'],
            'avg_score': nps_metrics['avg_score'],
            'promoters': nps_metrics['pct_promoters'],
            'detractors': nps_metrics['pct_detractors'],
            'nps': nps_metrics['nps']
        })
    return pd.DataFrame(results)


def analyze_by_time(df):
    """按时间分析 NPS 趋势"""
    df['month'] = pd.to_datetime(df['survey_date']).dt.to_period('M')
    results = []
    for month in sorted(df['month'].unique()):
        subset = df[df['month'] == month]
        nps_metrics = calculate_nps(subset)
        results.append({
            'month': str(month),
            'count': nps_metrics['total'],
            'avg_score': nps_metrics['avg_score'],
            'nps': nps_metrics['nps'],
            'promoters': nps_metrics['pct_promoters'],
            'detractors': nps_metrics['pct_detractors']
        })
    return pd.DataFrame(results)


def analyze_drivers(df):
    """识别 NPS 驱动因素"""
    drivers = []

    # 场景影响
    scenario_nps = df.groupby('primary_scenario')['nps_score'].mean().to_dict()
    max_scenario = max(scenario_nps, key=scenario_nps.get) if scenario_nps else None

    # 计划影响
    plan_nps = df.groupby('plan_type')['nps_score'].mean().to_dict()
    max_plan = max(plan_nps, key=plan_nps.get) if plan_nps else None

    # HVA 影响
    hva_impact = df[df['has_hva'] == 1]['nps_score'].mean() - df[df['has_hva'] == 0]['nps_score'].mean()

    # 采纳率与 NPS 相关性
    correlation = df['adoption_rate'].corr(df['nps_score'])

    drivers = [
        {'factor': '使用场景', 'insight': f'{max_scenario} 用户 NPS 最高' if max_scenario else '无数据'},
        {'factor': '计划类型', 'insight': f'{max_plan} 用户 NPS 最高' if max_plan else '无数据'},
        {'factor': 'HVA 完成', 'insight': f'HVA用户比非HVA用户高 {hva_impact:.2f} 分'},
        {'factor': '采纳率', 'insight': f'与 NPS 相关系数: {correlation:.3f}' if correlation else '无数据'}
    ]

    return pd.DataFrame(drivers)


# ============================================================
# 3. HTML 报告生成
# ============================================================

def generate_html_report(nps_summary, scenario_df, plan_df, time_df, drivers_df, output_path="output/nps_report.html"):
    """生成 NPS 报告"""

    # ===== 概览卡片 =====
    overview_cards = f"""
    <div class="stat-grid">
        <div class="stat-card"><div class="label">NPS</div><div class="value">{nps_summary['nps']:.1f}</div></div>
        <div class="stat-card"><div class="label">平均评分</div><div class="value">{nps_summary['avg_score']:.2f}</div></div>
        <div class="stat-card"><div class="label">推荐者</div><div class="value">{nps_summary['pct_promoters']:.1f}%</div></div>
        <div class="stat-card"><div class="label">被动者</div><div class="value">{nps_summary['pct_passives']:.1f}%</div></div>
        <div class="stat-card"><div class="label">贬损者</div><div class="value">{nps_summary['pct_detractors']:.1f}%</div></div>
        <div class="stat-card"><div class="label">总用户</div><div class="value">{nps_summary['total']:,}</div></div>
    </div>
    """

    # ===== 分类统计 =====
    category_rows = ""
    categories = [
        ('推荐者 (9-10分)', 'promoters', '#2ecc71'),
        ('被动者 (7-8分)', 'passives', '#f39c12'),
        ('贬损者 (0-6分)', 'detractors', '#e74c3c')
    ]
    for label, key, color in categories:
        count = nps_summary[key]
        pct = nps_summary[f'pct_{key}']
        category_rows += f"""
        <tr>
            <td><span style="display:inline-block;width:12px;height:12px;border-radius:50%;background:{color};"></span> {label}</td>
            <td>{count:,}</td>
            <td>{pct:.1f}%</td>
        </tr>
        """

    # ===== 按场景 =====
    scenario_rows = ""
    for _, row in scenario_df.iterrows():
        nps_color = '#2ecc71' if row['nps'] > 0 else '#e74c3c'
        scenario_rows += f"""
        <tr>
            <td><strong>{row['group']}</strong></td>
            <td>{int(row['count']):,}</td>
            <td>{row['avg_score']:.2f}</td>
            <td style="color:{nps_color};font-weight:bold;">{row['nps']:.1f}</td>
            <td>{row['promoters']:.1f}%</td>
            <td>{row['detractors']:.1f}%</td>
        </tr>
        """

    # ===== 按计划 =====
    plan_rows = ""
    for _, row in plan_df.iterrows():
        nps_color = '#2ecc71' if row['nps'] > 0 else '#e74c3c'
        plan_rows += f"""
        <tr>
            <td><strong>{row['group']}</strong></td>
            <td>{int(row['count']):,}</td>
            <td>{row['avg_score']:.2f}</td>
            <td style="color:{nps_color};font-weight:bold;">{row['nps']:.1f}</td>
        </tr>
        """

    # ===== 时间趋势 =====
    time_rows = ""
    for _, row in time_df.iterrows():
        nps_color = '#2ecc71' if row['nps'] > 0 else '#e74c3c'
        time_rows += f"""
        <tr>
            <td><strong>{row['month']}</strong></td>
            <td>{int(row['count']):,}</td>
            <td>{row['avg_score']:.2f}</td>
            <td style="color:{nps_color};font-weight:bold;">{row['nps']:.1f}</td>
        </tr>
        """

    # ===== 驱动因素 =====
    driver_rows = ""
    for _, row in drivers_df.iterrows():
        driver_rows += f"""
        <tr>
            <td><strong>{row['factor']}</strong></td>
            <td>{row['insight']}</td>
        </tr>
        """

    # 准备 Chart.js 数据
    time_records = time_df.to_dict('records')
    months = [str(row['month']) for row in time_records]
    nps_values = [float(row['nps']) for row in time_records]
    avg_scores = [float(row['avg_score']) for row in time_records]

    html = f'''<!DOCTYPE html>
<html lang="zh">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NPS 趋势分析 | Skill 5.1</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        *{{margin:0;padding:0;box-sizing:border-box}}
        body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f0f2f5;padding:40px 20px}}
        .container{{max-width:1400px;margin:0 auto}}

        .header{{background:white;border-radius:20px;padding:30px;margin-bottom:30px;text-align:center;box-shadow:0 2px 10px rgba(0,0,0,0.08)}}
        .header h1{{color:#1a1a2e;font-size:2rem}}
        .header .subtitle{{color:#666;margin-top:8px}}

        .section{{background:white;border-radius:20px;padding:25px;margin-bottom:30px;box-shadow:0 2px 10px rgba(0,0,0,0.08)}}
        .section h2{{color:#1a1a2e;font-size:1.2rem;margin-bottom:20px;padding-bottom:10px;border-bottom:2px solid #667eea}}

        .stat-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:16px}}
        .stat-card{{background:#f8f9fa;padding:20px;border-radius:16px;text-align:center;border-top:4px solid #667eea}}
        .stat-card .label{{font-size:0.8rem;color:#888}}
        .stat-card .value{{font-size:1.5rem;font-weight:bold;color:#1a1a2e}}

        .table-wrapper{{overflow-x:auto}}
        table{{width:100%;border-collapse:collapse;font-size:0.9rem}}
        th,td{{padding:10px 14px;text-align:center;border-bottom:1px solid #eee}}
        th{{background:#f8f9fa;font-weight:600;color:#667eea}}
        tr:hover td{{background:#fafafa}}

        .chart-container{{max-width:700px;margin:20px auto}}

        .insight-box{{background:#f0f4ff;padding:16px 20px;border-radius:12px;border-left:4px solid #667eea;margin-top:16px;line-height:1.8}}

        .footer{{text-align:center;padding:20px;color:#aaa;font-size:0.8rem}}

        @media(max-width:768px){{.stat-grid{{grid-template-columns:repeat(2,1fr)}}}}
    </style>
</head>
<body>
<div class="container">

    <div class="header">
        <h1>⭐ NPS 趋势分析</h1>
        <div class="subtitle">用户推荐意愿分析 · 趋势 · 分群 · 驱动因素</div>
    </div>

    <div class="section">
        <h2>📊 概览</h2>
        {overview_cards}
    </div>

    <div class="section">
        <h2>📋 NPS 分类</h2>
        <div class="table-wrapper">
            <table>
                <thead><tr><th>分类</th><th>用户数</th><th>占比</th></tr></thead>
                <tbody>{category_rows}</tbody>
            </table>
        </div>
        <div class="insight-box">
            💡 <strong>解读</strong>：NPS = {nps_summary['nps']:.1f}，其中推荐者 {nps_summary['pct_promoters']:.1f}%，贬损者 {nps_summary['pct_detractors']:.1f}%。
            {'✅ NPS 表现良好' if nps_summary['nps'] > 30 else '⚠️ NPS 偏低，需关注贬损者反馈' if nps_summary['nps'] > 0 else '❌ NPS 为负，需紧急干预'}
        </div>
    </div>

    <div class="section">
        <h2>⏱️ NPS 趋势 (月度)</h2>
        <div class="table-wrapper">
            <table>
                <thead><tr><th>月份</th><th>用户数</th><th>平均评分</th><th>NPS</th></tr></thead>
                <tbody>{time_rows}</tbody>
            </table>
        </div>
        <div class="chart-container">
            <canvas id="trendChart"></canvas>
        </div>
    </div>

    <div class="section">
        <h2>📋 按场景 NPS</h2>
        <div class="table-wrapper">
            <table>
                <thead><tr><th>场景</th><th>用户数</th><th>平均评分</th><th>NPS</th><th>推荐者</th><th>贬损者</th></tr></thead>
                <tbody>{scenario_rows}</tbody>
            </table>
        </div>
    </div>

    <div class="section">
        <h2>📋 按计划类型 NPS</h2>
        <div class="table-wrapper">
            <table>
                <thead><tr><th>计划</th><th>用户数</th><th>平均评分</th><th>NPS</th></tr></thead>
                <tbody>{plan_rows}</tbody>
            </table>
        </div>
    </div>

    <div class="section">
        <h2>🔍 NPS 驱动因素</h2>
        <div class="table-wrapper">
            <table>
                <thead><tr><th>因素</th><th>洞察</th></tr></thead>
                <tbody>{driver_rows}</tbody>
            </table>
        </div>
    </div>

    <div class="footer">
        <p>Generated by Skill 5.1: NPS 趋势分析</p>
    </div>
</div>

<script>
    const months = {json.dumps(months)};
    const npsValues = {json.dumps(nps_values)};
    const avgScores = {json.dumps(avg_scores)};

    const ctx = document.getElementById('trendChart').getContext('2d');
    new Chart(ctx, {{
        type: 'line',
        data: {{
            labels: months,
            datasets: [
                {{
                    label: 'NPS',
                    data: npsValues,
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102,126,234,0.1)',
                    fill: true,
                    tension: 0.3,
                    pointRadius: 6,
                    pointBackgroundColor: '#667eea',
                    yAxisID: 'y'
                }},
                {{
                    label: '平均评分',
                    data: avgScores,
                    borderColor: '#f39c12',
                    backgroundColor: 'rgba(243,156,18,0.1)',
                    fill: true,
                    tension: 0.3,
                    pointRadius: 6,
                    pointBackgroundColor: '#f39c12',
                    yAxisID: 'y'
                }}
            ]
        }},
        options: {{
            responsive: true,
            plugins: {{
                legend: {{ position: 'top' }},
                tooltip: {{
                    callbacks: {{
                        label: function(context) {{
                            return context.dataset.label + ': ' + context.raw.toFixed(1);
                        }}
                    }}
                }}
            }},
            scales: {{
                y: {{
                    beginAtZero: true,
                    title: {{ display: true, text: '分数' }}
                }}
            }}
        }}
    }});
</script>
</body>
</html>'''

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"✅ Report saved: {output_path}")
    return output_path


# ============================================================
# 4. 主函数
# ============================================================

def main():
    print("=" * 60)
    print("Skill 5.1: NPS 趋势分析")
    print("=" * 60)

    df = load_data()
    print(f"Loaded {len(df)} users")

    print("\n📊 Analyzing NPS...")
    nps_summary = calculate_nps(df)

    print("\n📊 Analyzing by scenario...")
    scenario_df = analyze_by_scenario(df)

    print("\n📊 Analyzing by plan...")
    plan_df = analyze_by_plan(df)

    print("\n📊 Analyzing time trend...")
    time_df = analyze_by_time(df)

    print("\n📊 Identifying drivers...")
    drivers_df = analyze_drivers(df)

    print("\n" + "-" * 50)
    print("NPS RESULTS")
    print("-" * 50)
    print(f"  NPS: {nps_summary['nps']:.1f}")
    print(f"  Avg Score: {nps_summary['avg_score']:.2f}")
    print(f"  Promoters: {nps_summary['pct_promoters']:.1f}%")
    print(f"  Passives: {nps_summary['pct_passives']:.1f}%")
    print(f"  Detractors: {nps_summary['pct_detractors']:.1f}%")
    print(f"  Total: {nps_summary['total']:,}")

    print("\n📄 Generating HTML report...")
    report_path = generate_html_report(nps_summary, scenario_df, plan_df, time_df, drivers_df)

    print("\n" + "=" * 60)
    print("✅ DONE!")
    print("=" * 60)
    print(f"\n📁 Open report: {report_path}")


if __name__ == "__main__":
    main()
