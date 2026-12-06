from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
FILES = {"agents":"agents.csv", "regions":"regions.csv", "ruptures":"ruptures_liquidite.csv", "evenements":"evenements.csv", "monthly":"transactions_mensuelles_agents.csv", "churn":"synthese_agents_churn.csv"}
C = {"navy":"#102A43", "green":"#087F68", "mint":"#DDF5EC", "coral":"#E76F51", "amber":"#F2A541", "ink":"#243B53", "muted":"#627D98"}
PRIORITIES = ["1. Appeler cette semaine", "2. Surveiller", "3. Pas de suivi prioritaire"]

@st.cache_data(show_spinner="Chargement des données Teranga Pay…")
def load_data(data_dir=None):
    """Charge les six sources légères et retourne les référentiels enrichis."""
    root = Path(data_dir) if data_dir is not None else BASE_DIR
    a = pd.read_csv(root / FILES["agents"])
    g = pd.read_csv(root / FILES["regions"])
    r = pd.read_csv(root / FILES["ruptures"])
    e = pd.read_csv(root / FILES["evenements"])
    m = pd.read_csv(root / FILES["monthly"])
    c = pd.read_csv(root / FILES["churn"])
    for col in ["date_recrutement"]: a[col] = pd.to_datetime(a[col], errors="coerce")
    r["date_incident"] = pd.to_datetime(r.date_incident, errors="coerce")
    e["date_evenement"] = pd.to_datetime(e.date_evenement, errors="coerce")
    c["date_derniere_transaction"] = pd.to_datetime(c.date_derniere_transaction, errors="coerce")
    c["statut_churn"] = c.statut_churn.astype(bool)
    m["mois"] = pd.to_datetime(m.mois.astype(str) + "-01", errors="coerce")
    r = r.merge(c[["id_agent", "statut_churn"]], on="id_agent", how="left", validate="many_to_one")
    r = r.merge(a[["id_agent", "region", "type_point", "milieu"]], on="id_agent", how="left", validate="many_to_one")
    return a, g, r, e, m, c

def _style(fig):
    fig.update_layout(template="plotly_white", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font={"family":"DM Sans, sans-serif","color":C["ink"],"size":12}, margin={"l":10,"r":16,"t":32,"b":12}, hoverlabel={"bgcolor":"white"})
    fig.update_xaxes(showgrid=True, gridcolor="#EDF1F4", zeroline=False)
    fig.update_yaxes(showgrid=False, zeroline=False)
    return fig

def _metric(col, label, value, note, accent):
    col.markdown(f'<div class="metric" style="border-top:3px solid {accent}"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>', unsafe_allow_html=True)

def _fmt(n): return f"{n:,.0f}".replace(",", " ")

def _priority_metrics(frame):
    return int(frame.priorite_appel.eq(PRIORITIES[0]).sum()), int(frame.priorite_appel.eq(PRIORITIES[1]).sum())

def render_app():
    st.set_page_config(page_title="Teranga Pay | Activité & churn", page_icon="◈", layout="wide", initial_sidebar_state="expanded")
    st.markdown("""<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
    :root{--navy:#102A43;--green:#087F68;--paper:#F4F7F8}.stApp{background:var(--paper);color:var(--navy);font-family:'DM Sans',sans-serif}[data-testid="stHeader"]{background:transparent}[data-testid="stSidebar"]{background:#fff;border-right:1px solid #E5ECF1}.block-container{padding-top:1.35rem;padding-bottom:3rem;max-width:1500px}
    .hero{background:linear-gradient(112deg,#102A43,#17465A 58%,#087F68);border-radius:22px;padding:30px 36px;color:white;position:relative;overflow:hidden;box-shadow:0 16px 38px #102A4320;margin-bottom:18px}.hero:after{content:'◈';position:absolute;right:5%;top:-46px;font-size:230px;color:#ffffff0c;font-weight:800}.eyebrow{text-transform:uppercase;letter-spacing:.19em;color:#A7E5D0;font-size:11px;font-weight:700}.hero h1{font-family:'Manrope',sans-serif;color:white;font-size:31px;letter-spacing:-.04em;margin:7px 0 5px}.hero p{color:#D7E5E9;margin:0;font-size:14px}.hero-tag{display:inline-flex;margin-top:18px;background:#ffffff18;border:1px solid #ffffff26;border-radius:999px;padding:6px 11px;font-size:11px;color:#e8f8f2}
    .metric{background:white;border:1px solid #E8EEF1;border-radius:16px;padding:18px 19px;min-height:112px;box-shadow:0 5px 18px #102A4308}.metric-label{font-size:11px;color:#627D98;font-weight:700;text-transform:uppercase;letter-spacing:.09em}.metric-value{font-family:'Manrope',sans-serif;color:#102A43;font-size:28px;line-height:1.2;font-weight:800;margin:8px 0 4px;letter-spacing:-.04em}.metric-note{font-size:11px;color:#8296A8}.section-title{font-family:'Manrope',sans-serif;font-size:20px;color:#102A43;font-weight:800;letter-spacing:-.03em;margin:8px 0 2px}.section-sub{color:#72869A;font-size:12px;margin-bottom:13px}.notice{border-left:4px solid #F2A541;border-radius:8px;padding:12px 15px;background:#FFF8E9;color:#624915;font-size:13px;margin:10px 0 16px}.pulse{display:flex;gap:24px;align-items:center;background:white;border:1px solid #E8EEF1;border-radius:12px;padding:10px 16px;margin:0 0 16px;color:#52606D;font-size:12px}.pulse b{color:#102A43;font-size:15px}div[data-testid="stTabs"] button{font-weight:700}
    </style>""", unsafe_allow_html=True)
    try: agents, regions, incidents, events, monthly, churn = load_data()
    except Exception as exc: st.error(f"Chargement impossible : {exc}. Vérifiez la présence des six CSV légers à côté de app.py."); st.stop()
    tx_start, tx_end = monthly.mois.min(), monthly.mois.max()
    cutoff = str(churn.fenetre_churn_debut.iloc[0])
    st.markdown(f'<div class="hero"><div class="eyebrow">Teranga Pay · intelligence réseau</div><h1>Activité, churn & continuité de liquidité</h1><p>Repérez les fragilités réseau et transformez les signaux d’activité en actions terrain.</p><span class="hero-tag">● Transactions observées du {tx_start:%d/%m/%Y} au {(tx_end + pd.offsets.MonthEnd(0)):%d/%m/%Y} · état au 30/09/2026</span></div>', unsafe_allow_html=True)
    st.sidebar.markdown("## ◈ Pilotage réseau"); st.sidebar.caption("Les filtres s'appliquent aux vues et aux exports.")
    ro=sorted(agents.region.dropna().unique()); pr=sorted(agents.type_point.dropna().unique()); mo=sorted(agents.milieu.dropna().unique())
    sr=st.sidebar.multiselect("Région",ro,default=ro); sp=st.sidebar.multiselect("Type de point",pr,default=pr); sm=st.sidebar.multiselect("Milieu",mo,default=mo)
    af=agents[agents.region.isin(sr)&agents.type_point.isin(sp)&agents.milieu.isin(sm)].copy()
    ids=set(af.id_agent); cf=churn[churn.id_agent.isin(ids)].copy(); mf=monthly[monthly.id_agent.isin(ids)].copy(); rf=incidents[incidents.id_agent.isin(ids)].copy()
    if af.empty: st.warning("Aucun agent dans ce périmètre."); st.stop()
    total_agents=af.id_agent.nunique(); nchurn=int(cf.statut_churn.sum()); nactive=total_agents-nchurn
    ncall,nwatch=_priority_metrics(cf); suc_tx=int(mf.nb_transactions.sum()); volume=float(mf.volume_fcfa.sum()); incident_count=len(rf)
    lost_month=float(cf.loc[cf.statut_churn,"volume_mensuel_fcfa"].sum())
    k=st.columns(4)
    _metric(k[0],"Taux de churn",f"{100*nchurn/max(total_agents,1):.1f}%",f"{nchurn:,} churnés · seuil opérationnel 30 j".replace(","," "),C["coral"])
    _metric(k[1],"Agents actifs",_fmt(nactive),f"sur {total_agents:,} agents filtrés".replace(","," "),C["green"])
    _metric(k[2],"Volume perdu / mois",f"{lost_month/1_000_000:,.1f} M".replace(","," "),"M FCFA estimés · agents churnés",C["amber"])
    _metric(k[3],"À appeler cette semaine",_fmt(ncall),"Liste prioritaire selon les règles de suivi",C["navy"])
    st.markdown(f'<div class="pulse"><span>Volume total observé</span><b>{_fmt(volume)} FCFA</b><span>Transactions réussies</span><b>{_fmt(suc_tx)}</b><span>Incidents de liquidité</span><b>{_fmt(incident_count)}</b></div>',unsafe_allow_html=True)
    st.markdown(f'<div class="notice"><b>Repères :</b> churn opérationnel = aucune transaction réussie depuis le {cutoff} (fenêtre de 30 jours) ou aucune transaction observée. Le volume perdu/mois est l’estimation des volumes mensuels moyens des agents churnés. « Activité vs habitude » compare les transactions réussies de septembre 2026 à la moyenne mensuelle d’octobre 2025–août 2026; quand cette base est nulle, le ratio est fixé à 0 %. Priorités de suivi calculées ici : appeler si churné ou si activité ≤ 50 % avec au moins 1 rupture cash/mois; surveiller si activité < 80 % ou ruptures ≥ 0,5/mois. Seuils opérationnels explicités, faute de formule DAX lisible dans le modèle fourni.</div>',unsafe_allow_html=True)
    t1,t2,t3,t4,t5=st.tabs(["Tendances & Vue d'ensemble","Ruptures de liquidité","Événements calendaires","Suivi global / Export CSV","Agents à appeler"])
    with t1:
        st.markdown('<div class="section-title">Tendances mensuelles</div><div class="section-sub">Volumes et transactions réussies par mois, agents avec au moins une transaction réussie, et taux de churn par profil.</div>',unsafe_allow_html=True)
        moagg=mf.groupby("mois",as_index=False).agg(Transactions=("nb_transactions","sum"),Volume_FCFA=("volume_fcfa","sum"),Agents_actifs=("id_agent","nunique"))
        x,y=st.columns([1.2,1]); fig=px.line(moagg,x="mois",y="Agents_actifs",markers=True,color_discrete_sequence=[C["green"]],labels={"mois":"Mois","Agents_actifs":"Agents actifs"}); x.plotly_chart(_style(fig),use_container_width=True,config={"displayModeBar":False},key="monthly_active")
        fig=px.area(moagg,x="mois",y="Volume_FCFA",color_discrete_sequence=[C["navy"]],labels={"mois":"Mois","Volume_FCFA":"Volume (FCFA)"}); y.plotly_chart(_style(fig),use_container_width=True,config={"displayModeBar":False},key="monthly_volume")
        x,y=st.columns([.8,1.2]); dist=cf.statut_churn.map({False:"Actifs",True:"Churnés"}).value_counts().rename_axis("Statut").reset_index(name="Agents"); fig=px.pie(dist,names="Statut",values="Agents",hole=.66,color="Statut",color_discrete_map={"Actifs":C["green"],"Churnés":C["coral"]}); fig.update_traces(textinfo="label+percent"); x.plotly_chart(_style(fig),use_container_width=True,config={"displayModeBar":False},key="churn_donut")
        monthly_table=moagg.copy(); monthly_table["mois"]=monthly_table.mois.dt.strftime("%Y-%m"); y.dataframe(monthly_table.rename(columns={"mois":"Mois","Transactions":"Transactions réussies","Volume_FCFA":"Volume FCFA","Agents_actifs":"Agents actifs"}),use_container_width=True,hide_index=True)
        st.markdown('<div class="section-title">Churn par territoire et profil</div><div class="section-sub">Comparaison des taux au sein de chaque segment.</div>',unsafe_allow_html=True)
        for i,(col,title) in enumerate([("region","Région"),("milieu","Milieu"),("type_point","Type de point")]):
            base=cf.groupby(col).agg(Agents=("id_agent","nunique"),Churnes=("statut_churn","sum")).reset_index(); base["Taux_churn_pct"]=100*base.Churnes/base.Agents.clip(lower=1); base=base.sort_values("Taux_churn_pct",ascending=False)
            fig=px.bar(base,x=col,y="Taux_churn_pct",color="Taux_churn_pct",color_continuous_scale=[C["mint"],C["coral"]],hover_data={"Agents":True,"Churnes":True},labels={col:title,"Taux_churn_pct":"Taux de churn (%)"}); fig.update_layout(coloraxis_showscale=False); st.plotly_chart(_style(fig),use_container_width=True,config={"displayModeBar":False},key=f"segment_{i}")
    with t2:
        st.markdown('<div class="section-title">Ruptures de liquidité et statut réseau</div><div class="section-sub">Incidents enregistrés et association descriptive avec le churn; aucune causalité n’est inférée.</div>',unsafe_allow_html=True)
        class_order=["1. 0 rupture","2. >0 à <1","3. 1 à <2","4. 2 ou plus"]
        d=cf.groupby("classe_ruptures").agg(Agents=("id_agent","nunique"),Churnés=("statut_churn","sum")).reindex(class_order,fill_value=0).reset_index(); d["Taux_churn_pct"]=100*d.Churnés/d.Agents.clip(lower=1)
        fig=px.bar(d,x="classe_ruptures",y="Taux_churn_pct",color="classe_ruptures",color_discrete_sequence=["#80B9A5","#4D9C83",C["amber"],C["coral"]],text="Taux_churn_pct",hover_data={"Agents":True,"Churnés":True},labels={"classe_ruptures":"Ruptures de cash / mois","Taux_churn_pct":"Taux de churn (%)"}); fig.update_traces(texttemplate="%{text:.1f}%",showlegend=False); st.plotly_chart(_style(fig),use_container_width=True,config={"displayModeBar":False},key="churn_by_cash_class")
        st.dataframe(d.rename(columns={"classe_ruptures":"Classe de ruptures de cash mensuelles","Agents":"Agents","Churnés":"Churnés","Taux_churn_pct":"Taux de churn (%)"}),hide_index=True,use_container_width=True)
        rf=rf.copy(); rf["Groupe"]=rf.statut_churn.map({False:"Actifs",True:"Churnés"})
        cmp=cf.assign(Groupe=cf.statut_churn.map({False:"Actifs",True:"Churnés"})).groupby("Groupe").agg(Agents=("id_agent","nunique")).reset_index()
        incagg=rf.groupby("Groupe").agg(Incidents=("id_incident","count"),Duree_totale_h=("duree_heures","sum"),Duree_moyenne_h=("duree_heures","mean"),Agents_touches=("id_agent","nunique")).reset_index(); cmp=cmp.merge(incagg,on="Groupe",how="left").fillna(0); cmp["Incidents_par_agent"]=cmp.Incidents/cmp.Agents.clip(lower=1)
        x,y=st.columns(2); fig=px.bar(cmp,x="Groupe",y="Incidents_par_agent",color="Groupe",color_discrete_map={"Actifs":C["green"],"Churnés":C["coral"]},text="Incidents_par_agent",labels={"Incidents_par_agent":"Incidents / agent"}); fig.update_traces(texttemplate="%{text:.2f}"); fig.update_layout(showlegend=False); x.plotly_chart(_style(fig),use_container_width=True,config={"displayModeBar":False},key="incident_per_agent")
        fig=px.bar(rf.groupby(["Groupe","type_rupture"],as_index=False).agg(Incidents=("id_incident","count")),x="Groupe",y="Incidents",color="type_rupture",barmode="group",color_discrete_map={"Rupture cash":C["amber"],"Rupture e-money":C["coral"]},labels={"type_rupture":"Type de rupture"}); y.plotly_chart(_style(fig),use_container_width=True,config={"displayModeBar":False},key="liquidity_by_group")
        st.caption("Classes reconstruites à partir de la fréquence moyenne mensuelle des ruptures cash : 0; >0 à <1; 1 à <2; 2 ou plus. Le libellé du segment supérieur « 4. 2 ou plus » est confirmé dans le visuel Power BI; les autres libellés exacts de la colonne DAX ne sont pas exposés par les métadonnées disponibles.")
    with t3:
        st.markdown('<div class="section-title">Calendrier & saisonnalité</div><div class="section-sub">Volumes mensuels observés autour des événements calendrier référencés.</div>',unsafe_allow_html=True)
        days=mf.groupby("mois",as_index=False).agg(volume_fcfa=("volume_fcfa","sum")); days["mois_label"]=days.mois.dt.strftime("%Y-%m")
        fig=px.bar(days,x="mois_label",y="volume_fcfa",color_discrete_sequence=[C["amber"]],labels={"mois_label":"Mois","volume_fcfa":"Volume FCFA"}); st.plotly_chart(_style(fig),use_container_width=True,config={"displayModeBar":False},key="seasonality_volume")
        ev=events[events.date_evenement.between(tx_start,tx_end+pd.offsets.MonthEnd(0))].copy(); rows=[]
        for _,event in ev.iterrows():
            month=event.date_evenement.to_period("M"); mrow=mf[mf.mois.eq(month)]
            rows.append({"Événement":event.evenement,"Date":event.date_evenement.strftime("%Y-%m-%d"),"Région cible":event.region_ciblee,"Multiplicateur théorique":event.multiplicateur,"Jours avant/après":f"{int(event.jours_avant)}/{int(event.jours_apres)}","Volume du mois (FCFA)":float(mrow.volume_fcfa.sum()) if len(mrow) else 0})
        if rows:
            st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True); st.caption("Agrégats disponibles au mois seulement : le volume correspond au mois entier, pas à la fenêtre de l'événement. Le multiplicateur est une hypothèse de référence, non un résultat observé.")
        else: st.info("Aucun événement du calendrier ne tombe dans la période de transactions observée.")
    with t4:
        st.markdown('<div class="section-title">Suivi global & export</div><div class="section-sub">Vue consolidée des agents dans le périmètre filtré, avec statut, métriques transactionnelles et signaux de liquidité.</div>',unsafe_allow_html=True)
        show=cf.copy(); cols=["code_agent","nom_gerant","nom_point","region","milieu","type_point","statut_reseau","statut_churn","date_derniere_transaction","nb_transactions","volume_total_fcfa","volume_mensuel_fcfa","classe_ruptures","ruptures_par_mois","activite_vs_habitude_pct","priorite_appel"]
        labels={"code_agent":"Agent","nom_gerant":"Gérant","nom_point":"Point de service","region":"Région","milieu":"Milieu","type_point":"Type de point","statut_reseau":"Statut réseau","statut_churn":"Churné","date_derniere_transaction":"Dernière transaction","nb_transactions":"Transactions réussies","volume_total_fcfa":"Volume cumulé FCFA","volume_mensuel_fcfa":"Volume mensuel FCFA","classe_ruptures":"Classe ruptures cash","ruptures_par_mois":"Ruptures de cash / mois","activite_vs_habitude_pct":"Activité vs habitude (%)","priorite_appel":"Priorité"}
        show=show[cols].rename(columns=labels); st.caption(f"{len(show):,} agents dans le périmètre".replace(","," ")); st.dataframe(show,use_container_width=True,hide_index=True)
        st.download_button("Exporter la synthèse agents (CSV)",show.to_csv(index=False).encode("utf-8-sig"),file_name="teranga_pay_suivi_global.csv",mime="text/csv")
        txout=mf.copy(); txout["mois"]=txout.mois.dt.strftime("%Y-%m"); st.download_button("Exporter les tendances mensuelles (CSV)",txout.to_csv(index=False).encode("utf-8-sig"),file_name="teranga_pay_tendances_mensuelles.csv",mime="text/csv")
    with t5:
        st.markdown('<div class="section-title">Agents à appeler</div><div class="section-sub">Ordre d’action transparent : priorité urgente puis surveillance; les filtres de territoire restent actifs.</div>',unsafe_allow_html=True)
        p1,p2=st.columns(2); _metric(p1,"1. Appeler cette semaine",_fmt(ncall),"Priorité d’action immédiate",C["coral"]); _metric(p2,"2. Surveiller",_fmt(nwatch),"Signal de baisse ou de fragilité",C["amber"])
        priorities=st.multiselect("Priorité",PRIORITIES[:2],default=PRIORITIES[:2]); calls=cf[cf.priorite_appel.isin(priorities)].copy()
        calls["agent_label"]=calls.code_agent+" · "+calls.nom_gerant.fillna("")
        cols=["agent_label","region","milieu","type_point","priorite_appel","activite_vs_habitude_pct","ruptures_par_mois","volume_mensuel_fcfa"]
        view=calls[cols].rename(columns={"agent_label":"Agent","region":"Région","milieu":"Milieu","type_point":"Type de point","priorite_appel":"Priorité","activite_vs_habitude_pct":"Activité vs habitude (%)","ruptures_par_mois":"Ruptures de cash / mois","volume_mensuel_fcfa":"Volume mensuel (FCFA)"}).sort_values("Priorité")
        st.dataframe(view,use_container_width=True,hide_index=True,column_config={"Activité vs habitude (%)":st.column_config.NumberColumn(format="%.1f"),"Ruptures de cash / mois":st.column_config.NumberColumn(format="%.2f"),"Volume mensuel (FCFA)":st.column_config.NumberColumn(format="%d")})
        st.download_button("Exporter la liste d'appels (CSV)",view.to_csv(index=False).encode("utf-8-sig"),file_name="teranga_pay_liste_appels.csv",mime="text/csv")
        st.caption("Pour les agents sans transactions pendant la période de référence, activité vs habitude est fixée à 0 %. Volume mensuel : moyenne du volume transactionnel réussi par mois sur la période d'observation, mois sans activité compris.")
    st.markdown("---"); st.caption("Teranga Pay · Sources : agrégats des transactions réussies, agents.csv, ruptures_liquidite.csv, evenements.csv. Les transactions brutes ne sont pas incluses au déploiement.")

if __name__ == "__main__": render_app()
