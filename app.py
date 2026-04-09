import os
import streamlit as st
import pandas as pd
from databricks import sql
from pyvis.network import Network
import streamlit.components.v1 as components
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
import uuid

st.set_page_config(page_title="Healthcare Ontology Engine", layout="wide")
st.title("Healthcare Ontology Engine")

HOST = ""
TOKEN = ""
WAREHOUSE_ID =""

if not HOST or not TOKEN or not WAREHOUSE_ID:
    st.error("Missing Databricks connection settings. Set DATABRICKS_HOST, DATABRICKS_TOKEN, and DATABRICKS_WAREHOUSE_ID.")
    st.stop()


@st.cache_data(ttl=60)
def run_query(query: str) -> pd.DataFrame:
    with sql.connect(
        server_hostname=HOST,
        http_path=f"/sql/1.0/warehouses/{WAREHOUSE_ID}",
        access_token=TOKEN,
    ) as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()
            cols = [x[0] for x in cursor.description]
    return pd.DataFrame(rows, columns=cols)

def execute_query(query: str) -> None:
    """Execute a query without returning results (for INSERT/UPDATE)"""
    with sql.connect(
        server_hostname=HOST,
        http_path=f"/sql/1.0/warehouses/{WAREHOUSE_ID}",
        access_token=TOKEN,
    ) as conn:
        with conn.cursor() as cursor:
            cursor.execute(query)


def render_pyvis_graph(nodes_df: pd.DataFrame, edges_df: pd.DataFrame, file_path: str, height: int = 650) -> None:
    net = Network(height=f"{height}px", width="100%", directed=True)
    
    # Physics and spacing controls
    net.repulsion(
        node_distance=150, 
        central_gravity=0.2, 
        spring_length=150, 
        spring_strength=0.05, 
        damping=0.09
    )

    node_ids = set()
    for _, r in nodes_df.iterrows():
        node_id = str(r["node_id"]).strip()
        if not node_id:
            continue
        node_ids.add(node_id)
        net.add_node(
            node_id,
            label=str(r["node_name"]),
            title=str(r.get("node_title", "")),
            color=str(r.get("node_color", "#CCCCCC")),
            shape=str(r.get("node_shape", "dot")), # Shape mapped here
            size=25,
            font={"size": 22, "face": "Helvetica"}
        )

    for _, r in edges_df.iterrows():
        src = str(r["src_id"]).strip()
        dst = str(r["dst_id"]).strip()
        if src in node_ids and dst in node_ids:
            net.add_edge(
                src,
                dst,
                label=str(r.get("edge_label", "")),
                title=str(r.get("edge_title", "")),
                # Text backgrounds and thicker lines for visibility
                font={"size": 14, "align": "middle", "background": "rgba(255, 255, 255, 0.8)"},
                width=2,
                arrows={"to": {"scaleFactor": 1.2}}
            )

    # Adds the interactive physics menu to the bottom of your graph
    net.show_buttons(filter_=['physics'])

    net.save_graph(file_path)
    with open(file_path, "r", encoding="utf-8") as f:
        components.html(f.read(), height=height + 40)


tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Ontology Graph", "Patient Risk", "LLM Explanations", "Semantic Mapping", "🤖 AI Booking Agent"]
)

with tab1:
    st.subheader("Ontology Graph")
    
    # Updated toggle switch to include the Sankey Diagram
    view_style = st.radio(
        "Select Visualization:", 
        [
            "Sunburst Chart (Hierarchy)", 
            "Network Graph (Relationships)", 
            "Sankey Diagram (Flows)"
        ], 
        horizontal=True
    )

    if view_style == "Network Graph (Relationships)":
        # YOUR EXISTING PYVIS CODE
        nodes = run_query("""
            SELECT term_id AS node_id, term_name AS node_name, term_type
            FROM hackathon.health_ontology.ontology_terms
            WHERE term_id IS NOT NULL
        """)

        edges = run_query("""
            SELECT src_term_id AS src_id, dst_term_id AS dst_id, relationship_type
            FROM hackathon.health_ontology.ontology_relationships
            WHERE src_term_id IS NOT NULL AND dst_term_id IS NOT NULL
        """)

        color_map = {
            "Entity": "#6FA8DC",
            "Event": "#93C47D",
            "Outcome": "#E06666",
            "Category": "#FFD966",
        }
        
        shape_map = {
            "Entity": "dot",
            "Event": "diamond",
            "Outcome": "triangleDown",
            "Category": "square",
        }

        nodes["node_title"] = nodes["term_type"].astype(str)
        nodes["node_color"] = nodes["term_type"].map(color_map).fillna("#CCCCCC")
        nodes["node_shape"] = nodes["term_type"].map(shape_map).fillna("dot")

        edges["edge_label"] = edges["relationship_type"].astype(str)
        edges["edge_title"] = edges["relationship_type"].astype(str)

        render_pyvis_graph(nodes, edges, "/tmp/ontology_graph.html", height=700)
        st.caption("Ontology terms, hierarchy, and core semantic relationships.")

    elif view_style == "Sankey Diagram (Flows)":
        # NEW: THE SANKEY DIAGRAM CODE
        st.caption("Visualizing the directional flow of relationships between ontology terms.")

        # Query to join the relationship IDs with actual term names
        sankey_df = run_query("""
            SELECT 
                s.term_name AS source_name,
                d.term_name AS target_name,
                r.relationship_type,
                1 AS weight -- Default weight for ontology connections
            FROM hackathon.health_ontology.ontology_relationships r
            JOIN hackathon.health_ontology.ontology_terms s ON r.src_term_id = s.term_id
            JOIN hackathon.health_ontology.ontology_terms d ON r.dst_term_id = d.term_id
        """)

        if not sankey_df.empty:
            # 1. Create a unique list of all nodes (both sources and targets)
            all_nodes = list(set(sankey_df['source_name']).union(set(sankey_df['target_name'])))
            
            # 2. Map node names to integer indices (Plotly Sankey requirement)
            node_dict = {node: i for i, node in enumerate(all_nodes)}
            
            sankey_df['source_idx'] = sankey_df['source_name'].map(node_dict)
            sankey_df['target_idx'] = sankey_df['target_name'].map(node_dict)

            # 3. Build the Sankey figure
            fig = go.Figure(data=[go.Sankey(
                node = dict(
                  pad = 20,
                  thickness = 25,
                  line = dict(color = "black", width = 0.5),
                  label = all_nodes,
                  color = "#6FA8DC" # Giving nodes a clean default color
                ),
                link = dict(
                  source = sankey_df['source_idx'],
                  target = sankey_df['target_idx'],
                  value = sankey_df['weight'],
                  label = sankey_df['relationship_type'], # Hover text shows the relationship rule
                  color = "rgba(200, 200, 200, 0.4)" # Light grey transparent links
                )
            )])

            fig.update_layout(margin=dict(t=20, l=20, r=20, b=20), height=600)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("No relationship data found to build Sankey flow.")

    else:
        # YOUR EXISTING SUNBURST CHART CODE
        st.caption("Hierarchical breakdown of Healthcare Ontology categories and entities.")
        
        hierarchy_df = run_query("""
            SELECT 
                t.term_name AS child_term,
                COALESCE(p.term_name, 'Healthcare Ontology') AS parent_term
            FROM hackathon.health_ontology.ontology_terms t
            LEFT JOIN hackathon.health_ontology.ontology_terms p
              ON t.parent_term_id = p.term_id
        """)
        
        root_node = pd.DataFrame([{"child_term": "Healthcare Ontology", "parent_term": ""}])
        sunburst_data = pd.concat([root_node, hierarchy_df], ignore_index=True)
        
        fig = px.sunburst(
            sunburst_data,
            names='child_term',
            parents='parent_term',
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        
        fig.update_traces(textinfo="label", insidetextorientation='radial')
        fig.update_layout(margin=dict(t=20, l=20, r=20, b=20), height=600)
        
        st.plotly_chart(fig, use_container_width=True)

with tab2:
    risk_df = run_query("""
        SELECT patient_id, patient_name, encounter_count, risk_score, risk_level
        FROM hackathon.health_ontology.patient_risk_signals
        ORDER BY risk_score DESC, patient_id
    """)

    if risk_df.empty:
        st.warning("No patient risk data found.")
    else:
        # --- IMPROVEMENT 1: KPI Metrics Banner ---
        st.markdown("##### 📊 Risk Summary")
        col1, col2, col3 = st.columns(3)
        
        high_risk_count = len(risk_df[risk_df['risk_level'] == 'HIGH'])
        med_risk_count = len(risk_df[risk_df['risk_level'] == 'MEDIUM'])
        
        col1.metric("🚨 High Risk Patients", high_risk_count)
        col2.metric("⚠️ Medium Risk Patients", med_risk_count)
        col3.metric("🏥 Total Screened", len(risk_df))
        
        st.divider() # Adds a clean visual line

        # --- NEW: Search and Filter Controls ---
        col_search, col_filter = st.columns([2, 1])
        with col_search:
            search_term = st.text_input("🔍 Search by Patient Name or ID", "")
        with col_filter:
            risk_filter = st.multiselect(
                "Filter by Severity", 
                ["HIGH", "MEDIUM", "LOW"], 
                default=["HIGH", "MEDIUM", "LOW"]
            )

        # Apply the filters to the dataframe before styling
        filtered_df = risk_df[risk_df['risk_level'].isin(risk_filter)]
        if search_term:
            # Case-insensitive search across ID and Name
            filtered_df = filtered_df[
                filtered_df['patient_name'].str.contains(search_term, case=False, na=False) |
                filtered_df['patient_id'].str.contains(search_term, case=False, na=False)
            ]

        # --- IMPROVEMENT 2 & 3: Color Coding & Data Bars ---
        # Define a function to color the risk levels
        def color_risk_level(val):
            if val == 'HIGH':
                return 'color: #ff4b4b; font-weight: bold' # Streamlit Red
            elif val == 'MEDIUM':
                return 'color: #ffa421; font-weight: bold' # Streamlit Orange
            else:
                return 'color: #00cc96' # Streamlit Green

        # Apply the color styling to the FILTERED dataframe
        styled_risk_df = filtered_df.style.map(color_risk_level, subset=['risk_level'])

        # Render the upgraded dataframe
        st.dataframe(
            styled_risk_df,
            use_container_width=True,
            hide_index=True, 
            column_config={
                "patient_id": "Patient ID",
                "patient_name": "Patient Name",
                "encounter_count": st.column_config.NumberColumn(
                    "Encounters",
                    help="Number of recent hospital visits"
                ),
                "risk_score": st.column_config.ProgressColumn(
                    "Risk Score",
                    help="Calculated severity score (0 to 5)",
                    format="%d",
                    min_value=0,
                    max_value=5, 
                ),
                "risk_level": "Severity Level"
            }
        )

    if risk_df.empty:
        st.warning("No patient risk data found.")
    else:
        patient_id = st.selectbox("Select patient", risk_df["patient_id"].astype(str).tolist())

        patient_journey = run_query(f"""
            SELECT src_instance, dst_instance, relationship_type, confidence, reason
            FROM hackathon.health_ontology.inferred_relationships
            WHERE src_instance = '{patient_id}' OR dst_instance = '{patient_id}'
        """)

        st.write("Patient-linked relationships")
        st.dataframe(patient_journey, use_container_width=True)

        st.subheader("Patient Graph View")

        graph_nodes = set()
        for _, row in patient_journey.iterrows():
            graph_nodes.add(str(row["src_instance"]))
            graph_nodes.add(str(row["dst_instance"]))

        patient_nodes_rows = []
        for node_id in graph_nodes:
            node_color = "#6FA8DC"
            node_title = "Related instance"

            if node_id == patient_id:
                node_color = "#FFD966"
                node_title = "Selected patient"
            elif node_id.startswith("RISK_"):
                node_color = "#E06666"
                node_title = "Risk instance"
            elif node_id.startswith("E"):
                node_color = "#93C47D"
                node_title = "Encounter"
            elif node_id.startswith("D"):
                node_color = "#F6B26B"
                node_title = "Diagnosis"
            elif node_id.startswith("M"):
                node_color = "#8E7CC3"
                node_title = "Medication"
            elif node_id.startswith("L"):
                node_color = "#76A5AF"
                node_title = "Lab result"
            elif node_id.startswith("PR"):
                node_color = "#C27BA0"
                node_title = "Provider"

            patient_nodes_rows.append(
                {
                    "node_id": node_id,
                    "node_name": node_id,
                    "node_title": node_title,
                    "node_color": node_color,
                }
            )

        patient_nodes_df = pd.DataFrame(patient_nodes_rows)
        patient_edges_df = pd.DataFrame(
            {
                "src_id": patient_journey["src_instance"].astype(str),
                "dst_id": patient_journey["dst_instance"].astype(str),
                "edge_label": patient_journey["relationship_type"].astype(str),
                "edge_title": patient_journey["reason"].fillna("").astype(str),
            }
        )

        if not patient_nodes_df.empty:
            render_pyvis_graph(patient_nodes_df, patient_edges_df, "/tmp/patient_graph.html", height=550)
        else:
            st.info("No graph data available for this patient.")

        st.subheader("AI Explanation")
        llm_expl = run_query(f"""
            SELECT explanation
            FROM hackathon.health_ontology.llm_explanations
            WHERE patient_id = '{patient_id}'
        """)

        if not llm_expl.empty:
            st.success(str(llm_expl.iloc[0]["explanation"]))
        else:
            st.info("No explanation available for this patient.")

with tab3:
    st.subheader("LLM Explanations")

    llm_df = run_query("""
        SELECT patient_id, explanation, generated_at
        FROM hackathon.health_ontology.llm_explanations
        ORDER BY patient_id
    """)

    st.dataframe(llm_df, use_container_width=True)

with tab4:
    st.subheader("Semantic Mapping")

    annotations_df = run_query("""
        SELECT source_table, source_column, mapped_term_id, confidence
        FROM hackathon.health_ontology.ontology_annotations
        ORDER BY source_table, source_column
    """)
    st.write("Ontology annotations")
    st.dataframe(annotations_df, use_container_width=True)

    instance_counts_df = run_query("""
        SELECT term_id, COUNT(*) AS instance_count
        FROM hackathon.health_ontology.ontology_instances
        GROUP BY term_id
        ORDER BY instance_count DESC, term_id
    """)
    st.write("Ontology instance counts")
    st.dataframe(instance_counts_df, use_container_width=True)


with tab5:
    st.subheader("🤖 Agentic AI Appointment Booking System")
    st.info("**Human-in-the-Loop Workflow**: AI analyzes patient risk and recommends appointments. Healthcare staff reviews and approves before booking.")
    
    # Fetch AI-generated recommendations
    try:
        recommendations_df = run_query("""
            SELECT 
                recommendation_id,
                patient_id,
                patient_name,
                appointment_type,
                specialty,
                priority,
                reason,
                status,
                created_at
            FROM hackathon.health_ontology.appointment_recommendations
            WHERE status = 'PENDING_APPROVAL'
            ORDER BY 
                CASE priority WHEN 'HIGH' THEN 1 WHEN 'MEDIUM' THEN 2 ELSE 3 END,
                created_at DESC
        """)
    except Exception as e:
        st.error(f"Error loading recommendations. Make sure you've run the booking infrastructure SQL (Cells 27-29 in DataPrep notebook). Error: {str(e)}")
        recommendations_df = pd.DataFrame()
    
    if recommendations_df.empty:
        st.warning("⚠️ No pending appointment recommendations found.")
        st.info("**To generate AI recommendations:** Run Cells 27-29 in your DataPrep notebook to create tables and generate recommendations based on patient risk.")
    else:
        st.markdown("### 📋 Pending AI Recommendations")
        st.dataframe(recommendations_df, use_container_width=True)
        
        st.markdown("---")
        st.markdown("### ✅ Review & Approve Appointments")
        
        # Select recommendation to approve
        rec_options = [f"{row['patient_name']} - {row['specialty']} ({row['priority']})" 
                       for _, row in recommendations_df.iterrows()]
        
        if rec_options:
            selected_idx = st.selectbox("Select recommendation to review", range(len(rec_options)), 
                                       format_func=lambda i: rec_options[i])
            
            selected_rec = recommendations_df.iloc[selected_idx]
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Patient Information**")
                st.write(f"**Name:** {selected_rec['patient_name']}")
                st.write(f"**Patient ID:** {selected_rec['patient_id']}")
                st.write(f"**Priority:** `{selected_rec['priority']}`")
                
            with col2:
                st.markdown("**Appointment Details**")
                st.write(f"**Type:** {selected_rec['appointment_type']}")
                st.write(f"**Specialty:** {selected_rec['specialty']}")
            
            st.markdown("**AI Recommendation Reasoning:**")
            st.info(selected_rec['reason'])
            
            # Human approval interface
            st.markdown("---")
            st.markdown("### 👨‍⚕️ Healthcare Staff Approval")
            
            approval_col1, approval_col2 = st.columns(2)
            
            with approval_col1:
                appointment_date = st.date_input(
                    "Appointment Date",
                    value=datetime.now() + timedelta(days=7),
                    min_value=datetime.now().date()
                )
                
            with approval_col2:
                appointment_time = st.selectbox(
                    "Appointment Time",
                    ["09:00 AM", "10:00 AM", "11:00 AM", "02:00 PM", "03:00 PM", "04:00 PM"]
                )
            
            # Get available providers for the specialty
            try:
                providers_df = run_query(f"""
                    SELECT provider_id, provider_name, specialty
                    FROM hackathon.health_ontology.providers
                    WHERE specialty = '{selected_rec['specialty']}'
                """)
            except:
                providers_df = pd.DataFrame()
            
            if not providers_df.empty:
                provider_options = [f"{row['provider_name']} ({row['provider_id']})" 
                                   for _, row in providers_df.iterrows()]
                selected_provider_idx = st.selectbox("Assign Provider", range(len(provider_options)),
                                                     format_func=lambda i: provider_options[i])
                selected_provider = providers_df.iloc[selected_provider_idx]
            else:
                st.warning(f"No providers available for {selected_rec['specialty']}. Using general assignment.")
                selected_provider = {"provider_id": "PR01", "provider_name": "General Staff"}
            
            staff_name = st.text_input("Approving Staff Name", value="Dr. Admin")
            notes = st.text_area("Additional Notes (optional)", 
                                placeholder="Any special instructions or considerations...")
            
            col_approve, col_reject = st.columns(2)
            
            with col_approve:
                if st.button("✅ Approve & Book Appointment", type="primary", use_container_width=True):
                    booking_id = f"BOOK_{str(uuid.uuid4())[:8].upper()}"
                    
                    # Insert booking
                    booking_query = f"""
                    INSERT INTO hackathon.health_ontology.appointment_bookings VALUES (
                        '{booking_id}',
                        '{selected_rec['recommendation_id']}',
                        '{selected_rec['patient_id']}',
                        '{selected_rec['patient_name']}',
                        '{selected_rec['appointment_type']}',
                        '{selected_rec['specialty']}',
                        '{appointment_date}',
                        '{appointment_time}',
                        '{selected_provider['provider_id']}',
                        'CONFIRMED',
                        '{staff_name}',
                        current_timestamp(),
                        '{notes.replace("'", "''")}'
                    )
                    """
                    
                    # Update recommendation status
                    update_query = f"""
                    UPDATE hackathon.health_ontology.appointment_recommendations
                    SET status = 'APPROVED'
                    WHERE recommendation_id = '{selected_rec['recommendation_id']}'
                    """
                    
                    try:
                        execute_query(booking_query)
                        execute_query(update_query)
                        st.success(f"✅ Appointment booked successfully! Booking ID: {booking_id}")
                        st.balloons()
                        st.cache_data.clear()
                        st.rerun()
                    except Exception as e:
                        st.error(f"Booking failed: {str(e)}")
            
            with col_reject:
                if st.button("❌ Reject Recommendation", use_container_width=True):
                    reject_query = f"""
                    UPDATE hackathon.health_ontology.appointment_recommendations
                    SET status = 'REJECTED'
                    WHERE recommendation_id = '{selected_rec['recommendation_id']}'
                    """
                    
                    try:
                        execute_query(reject_query)
                        st.warning("Recommendation rejected by staff.")
                        st.cache_data.clear()
                        st.rerun()
                    except Exception as e:
                        st.error(f"Rejection failed: {str(e)}")
    
    # Show confirmed bookings
    st.markdown("---")
    st.markdown("### 📅 Confirmed Appointments")
    
    try:
        bookings_df = run_query("""
            SELECT 
                booking_id,
                patient_name,
                appointment_type,
                specialty,
                appointment_date,
                appointment_time,
                provider_id,
                status,
                approved_by,
                approved_at
            FROM hackathon.health_ontology.appointment_bookings
            WHERE status = 'CONFIRMED'
            ORDER BY appointment_date, appointment_time
        """)
    except:
        bookings_df = pd.DataFrame()
    
    if bookings_df.empty:
        st.info("No confirmed appointments yet.")
    else:
        st.dataframe(bookings_df, use_container_width=True)
