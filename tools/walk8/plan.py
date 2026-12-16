import cv2,numpy as np,json
from scipy.spatial import cKDTree
m=cv2.imread('tools/walk8/mask.png',0)
d=cv2.distanceTransform((m>245).astype('uint8'),2,5)
z,x=np.mgrid[:1400,:1400]
inside=(x>8)&(z>35)&(((x<960)&(z<1149))|((x<1160)&(z>675)&(z<1149))|((x<368)&(z>1150)&(z<1285)))
_,l,s,c=cv2.connectedComponentsWithStats(((d>=np.where(z>1150,14,17))&inside).astype('uint8'))
valid=np.where((s[:,4]>3400)&(np.arange(len(s))!=0))[0]
print([(i,s[i,4],c[i]) for i in valid])
area=np.isin(l,valid)
p=np.stack(np.where(area)[::-1],-1)[::2]
points=[[200,680]]
dist=np.full(len(p),1e6)
for i in range(559):
 dist=np.minimum(dist,np.sum((p-points[-1])**2,axis=1))
 points.append(p[np.argmax(dist)].tolist())
pts=np.array(points)
print('minimum separation',np.sqrt(np.min(cKDTree(pts).query(pts,k=2)[0][:,1]**2)))
# Keep full resolution so cells on the clearance contour are walkable.
cv2.imwrite('walk8/paths.png',area.astype('uint8')*255)
img=cv2.cvtColor(m,cv2.COLOR_GRAY2BGR)
for i,(a,b) in enumerate(points):cv2.circle(img,(a,b),6,(15,142,65),-1)
cv2.imwrite('tools/walk8/check.png',cv2.resize(img,(560,560),interpolation=cv2.INTER_AREA))
json.dump(dict(points=(pts/100).tolist(),eye=1.62),open('walk8/nav.json','w'))
