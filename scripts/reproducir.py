import io, zipfile, sys
import numpy as np
import xarray as xr
import pandas as pd
z=zipfile.ZipFile(sys.argv[1]); rows=[]
for layer in ['top','avg','bot']:
    a,b=[xr.open_dataset(io.BytesIO(z.read(f'{s}\\sheet_{layer}.nc'))) for s in ['original','nueva']]
    for k in ['X','Y','T','BATH','LATITUDE','LONGITUDE']:
        assert np.array_equal(a[k].values,b[k].values,equal_nan=True), k
    def vals(ds,k):
        v=ds[k].values.astype('float64'); return np.where(np.abs(v)<1e10,v,np.nan)
    for k in ['HEIGHT','TEMPERATURE','SALINITY','U_VELOCITY','V_VELOCITY','SPEED','VECTOR_DIFF']:
        if k=='SPEED': x,y=[np.hypot(vals(d,'U_VELOCITY'),vals(d,'V_VELOCITY')) for d in [a,b]]
        elif k=='VECTOR_DIFF':
            y=np.hypot(vals(b,'U_VELOCITY')-vals(a,'U_VELOCITY'),vals(b,'V_VELOCITY')-vals(a,'V_VELOCITY')); x=np.zeros_like(y)
        else: x,y=[vals(d,k) for d in [a,b]]
        m=np.isfinite(x)&np.isfinite(y); x,y=x[m],y[m]; d=y-x
        rows.append([layer,k,len(d),d.mean(),np.abs(d).mean(),np.sqrt(np.mean(d*d)),np.max(np.abs(d)),x.mean(),y.mean()])
pd.DataFrame(rows,columns=['layer','variable','N','mean_delta','MAE','RMSE','max_abs_delta','original_mean','new_mean']).to_csv('metricas_recalculadas.csv',index=False)
