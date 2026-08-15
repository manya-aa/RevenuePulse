from pathlib import Path
import pandas as pd

def build_excel_report(path, metrics, monthly, movement, customer_movement, customers, events, quality, start, end, anomalies=None):
    path=Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(path, engine="xlsxwriter", datetime_format="yyyy-mm-dd") as writer:
        wb=writer.book
        title=wb.add_format({"bold":True,"font_size":20})
        subtitle=wb.add_format({"italic":True})
        header=wb.add_format({"bold":True,"border":1})
        money=wb.add_format({"num_format":'$#,##0.00'})
        pct=wb.add_format({"num_format":'0.00"%"'})
        integer=wb.add_format({"num_format":'#,##0'})
        good=wb.add_format({"bold":True,"font_size":14})
        bad=wb.add_format({"bold":True,"font_size":14})

        dash=wb.add_worksheet("Dashboard"); dash.hide_gridlines(2)
        dash.set_column("A:A",22); dash.set_column("B:B",18); dash.set_column("C:C",4)
        dash.set_column("D:D",22); dash.set_column("E:E",18); dash.set_column("F:F",4); dash.set_column("G:N",15)
        dash.write("A1","RevenuePulse",title)
        dash.write("A2",f"SaaS Revenue Intelligence | {start} → {end}",subtitle)

        cards=[("A4","Beginning MRR",metrics["Beginning MRR"],money),("D4","Ending MRR",metrics["Ending MRR"],money),
               ("G4","NRR",metrics["NRR %"],pct),("J4","Active Customers",metrics["Active Customers"],integer),
               ("A7","New MRR",metrics["New MRR"],money),("D7","Expansion",metrics["Expansion MRR"],money),
               ("G7","Contraction",metrics["Contraction MRR"],money),("J7","Churn",metrics["Churned MRR"],money)]
        for cell,label,val,fmt in cards:
            col=ord(cell[0])-65; row=int(cell[1:])-1
            dash.write(row,col,label,header); dash.write(row+1,col,val or 0,fmt)
        dash.write("A10","Reconciliation",header); dash.write("A11","PASS" if abs(metrics["Reconciliation Difference"])<=.01 else "FAIL",good if abs(metrics["Reconciliation Difference"])<=.01 else bad)
        dash.write("D10","Data Quality",header); dash.write("D11",quality["status"],good if quality["passed"] else bad)

        monthly.to_excel(writer,sheet_name="Monthly MRR",index=False)
        movement.to_excel(writer,sheet_name="MRR Movement",index=False)
        customer_movement.to_excel(writer,sheet_name="Customer Movement",index=False)
        customers.to_excel(writer,sheet_name="Customers",index=False)
        events.to_excel(writer,sheet_name="Events",index=False)

        qrows=[["PASS","All data-quality checks passed."]] if not quality["errors"] else [["FAIL",e] for e in quality["errors"]]
        pd.DataFrame(qrows,columns=["Status","Check"]).to_excel(writer,sheet_name="Data Quality",index=False)
        if anomalies is not None:
            anomalies.to_excel(writer, sheet_name="Anomalies", index=False)

        top=customer_movement.sort_values("ending_mrr",ascending=False).head(10)
        top.to_excel(writer,sheet_name="Top Customers",index=False)

        bridge=pd.DataFrame({"Component":["Beginning MRR","New","Expansion","Contraction","Churn","Reactivation","Ending MRR"],
                             "MRR":[metrics["Beginning MRR"],metrics["New MRR"],metrics["Expansion MRR"],-metrics["Contraction MRR"],-metrics["Churned MRR"],metrics["Reactivation MRR"],metrics["Ending MRR"]]})
        bridge.to_excel(writer,sheet_name="Revenue Bridge",index=False)

        if "Anomalies" in writer.sheets:
            writer.sheets["Anomalies"].set_column(0,6,20)
        for name in writer.sheets:
            ws=writer.sheets[name]; ws.freeze_panes(1,0)
            if name!="Dashboard": ws.set_column(0,20,18)

        writer.sheets["Monthly MRR"].set_column("B:B",18,money)
        writer.sheets["MRR Movement"].set_column("B:B",18,money)
        writer.sheets["Customer Movement"].set_column("E:G",18,money)
        writer.sheets["Top Customers"].set_column("E:G",18,money)
        writer.sheets["Revenue Bridge"].set_column("B:B",18,money)

        # 1: Monthly MRR line chart
        c1=wb.add_chart({"type":"line"})
        c1.add_series({"name":"Ending MRR","categories":["Monthly MRR",1,0,len(monthly),0],"values":["Monthly MRR",1,1,len(monthly),1],"marker":{"type":"circle","size":5}})
        c1.set_title({"name":"Monthly Ending MRR"}); c1.set_y_axis({"name":"MRR ($)"}); c1.set_legend({"none":True})
        dash.insert_chart("A14",c1,{"x_scale":1.25,"y_scale":1.1})

        # 2: Movement column chart
        c2=wb.add_chart({"type":"column"})
        c2.add_series({"name":"MRR Movement","categories":["MRR Movement",1,0,len(movement),0],"values":["MRR Movement",1,1,len(movement),1]})
        c2.set_title({"name":"MRR Movement"}); c2.set_y_axis({"name":"MRR ($)"})
        dash.insert_chart("H14",c2,{"x_scale":1.25,"y_scale":1.1})

        # 3: Top customer bar chart
        c3=wb.add_chart({"type":"bar"})
        c3.add_series({"name":"Ending MRR","categories":["Top Customers",1,1,len(top),1],"values":["Top Customers",1,5,len(top),5]})
        c3.set_title({"name":"Top 10 Customers by Ending MRR"}); c3.set_x_axis({"name":"MRR ($)"})
        dash.insert_chart("A38",c3,{"x_scale":1.25,"y_scale":1.1})

        # 4: Revenue bridge
        c4=wb.add_chart({"type":"column"})
        c4.add_series({"name":"MRR","categories":["Revenue Bridge",1,0,len(bridge),0],"values":["Revenue Bridge",1,1,len(bridge),1]})
        c4.set_title({"name":"Revenue Bridge"}); c4.set_y_axis({"name":"MRR ($)"})
        dash.insert_chart("H38",c4,{"x_scale":1.25,"y_scale":1.1})
    return path
