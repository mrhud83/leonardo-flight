#include <math.h>
/* plain z-buffer: nearest triangle per pixel, +1 for front side, negative for back side, 0 nothing */
void zbuf(int nt,const int*T,const float*P,int w,int h,float*Z,int*id){for(int i=0;i<w*h;i++){Z[i]=-1e9f;id[i]=0;}
for(int t=0;t<nt;t++){const float*a=P+3*T[3*t],*b=P+3*T[3*t+1],*c=P+3*T[3*t+2];float ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);if(fabsf(ar)<1e-9f)continue;
int x0=ceilf(fminf(a[0],fminf(b[0],c[0]))),x1=floorf(fmaxf(a[0],fmaxf(b[0],c[0]))),y0=ceilf(fminf(a[1],fminf(b[1],c[1]))),y1=floorf(fmaxf(a[1],fmaxf(b[1],c[1])));if(x0<0)x0=0;if(y0<0)y0=0;if(x1>=w)x1=w-1;if(y1>=h)y1=h-1;
for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float u=((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/ar,v=((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/ar;if(u<-1e-4f||v<-1e-4f||u+v>1.0001f)continue;float z=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]);int k=y*w+x;if(z>Z[k]){Z[k]=z;id[k]=ar>0?t+1:-(t+1);}}}}
