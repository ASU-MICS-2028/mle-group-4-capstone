"""How a GridWatch site is located (owner: A). Prints aggregates only: no coordinates are printed or saved.

Questions: do all devices of a site share one coordinate? how far apart are sites? does a site change district?
Sample: every 30th raw day 2018-07-01..2023-12-31.

    python src/outage/eda/site_geography.py <raw folder with 2018/ ... 2023/>
"""
import polars as pl, math, sys
from datetime import date, timedelta
from pathlib import Path
raw=Path(sys.argv[1])
files=[]; d=date(2018,7,1)
while d<=date(2023,12,31):
    f=raw/str(d.year)/f"{d}.csv"
    if f.exists(): files.append(f)
    d+=timedelta(days=30)
rows=[]
for f in files:
    df=(pl.scan_csv(f,infer_schema=False).select("core_id","site_id","district","site_latitude","site_longitude")
        .with_columns(lat=pl.col("site_latitude").cast(pl.Float64,strict=False),lon=pl.col("site_longitude").cast(pl.Float64,strict=False))
        .group_by("core_id","site_id").agg(district=pl.col("district").first(),lat=pl.col("lat").median(),lon=pl.col("lon").median(),
            n_coord=pl.struct("lat","lon").n_unique()).collect())
    rows.append(df.with_columns(day=pl.lit(f.stem)))
dev=pl.concat(rows)
print("sampled days:",len(files)," device-day rows:",dev.height)
print("coordinate values per device per day: share with exactly 1 ->",round((dev["n_coord"]==1).mean(),3))
print("null coords share:", round(dev["lat"].is_null().mean(),4))
# per site per day: devices with identical coords?
sd=dev.group_by("site_id","day").agg(n_dev=pl.len(),n_pts=pl.struct("lat","lon").n_unique(),
    dlat=(pl.col("lat").max()-pl.col("lat").min()),dlon=(pl.col("lon").max()-pl.col("lon").min()),lat0=pl.col("lat").mean())
sd=sd.with_columns(spread_m=((pl.col("dlat")*111_000)**2+(pl.col("dlon")*111_000*(pl.col("lat0")*math.pi/180).cos())**2).sqrt())
m=sd.filter(pl.col("n_dev")>=2)
print("\nsite-days with >=2 devices:",m.height)
print("  share where all devices share ONE identical coordinate:",round((m["n_pts"]==1).mean(),3))
print("  site spread (max lat/lon extent, m) quantiles p50/p75/p90/p99:",[round(m["spread_m"].quantile(q),0) for q in (.5,.75,.9,.99)])
# site location stability over time
site=dev.group_by("site_id").agg(district=pl.col("district").mode().first(),lat=pl.col("lat").median(),lon=pl.col("lon").median(),
    n_dev=pl.col("core_id").n_unique(),n_days=pl.col("day").n_unique(),n_districts=pl.col("district").n_unique())
print("\nsites:",site.height," sites in >1 district:",(site["n_districts"]>1).sum())
# nearest neighbour distance between site centroids
import numpy as np
s=site.drop_nulls(["lat","lon"]); la=np.radians(s["lat"].to_numpy()); lo=np.radians(s["lon"].to_numpy())
dl=la[:,None]-la[None,:]; dn=lo[:,None]-lo[None,:]
a=np.sin(dl/2)**2+np.cos(la[:,None])*np.cos(la[None,:])*np.sin(dn/2)**2; D=2*6371000*np.arcsin(np.sqrt(a)); np.fill_diagonal(D,np.inf)
nn=D.min(1); print("nearest other site (m) p10/p50/p90:",[round(float(np.quantile(nn,q))) for q in (.1,.5,.9)])
print("sites with another site within 50 m:",int((nn<50).sum()))
# decimal precision of coordinates
txt=pl.scan_csv(files[-1],infer_schema=False).select("site_latitude").head(2000).collect()["site_latitude"]
print("coordinate decimal places (sample):",txt.str.split(".").list.get(1).str.len_chars().value_counts().sort("count",descending=True).head(3).rows())
# per district: sites, median spread of site centroids
dist=site.group_by("district").agg(sites=pl.len()).sort("sites",descending=True)
print(dist.head(8).rows())
