// Path tracer for light that has bounced and for the shade of the sky (Embree). Every probe holds the light falling on a small surface facing +x -x +y -y +z -z.
// The sun's own light is left out: that is drawn live with its shadow. All times of day share the same paths, so six cost little more than one.
// g++ -O3 -march=native -ffast-math -o bake bake.cpp -lembree4 -lpthread
// usage: bake <dir with geo.bin sky.bin> <out dir> <cell m> <x0 z0 x1 z1> <rays> <threads> [coarse: 1 = fill all air up to 260 m over the ground]
#include <embree4/rtcore.h>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <array>
#include <unordered_map>
#include <unordered_set>
#include <algorithm>
#include <thread>
#include <atomic>
#include <chrono>
using namespace std; typedef uint64_t u64; typedef uint32_t u32;
struct V { float x, y, z; V operator+(V b) const { return {x+b.x,y+b.y,z+b.z}; } V operator-(V b) const { return {x-b.x,y-b.y,z-b.z}; } V operator*(float s) const { return {x*s,y*s,z*s}; } V operator*(V b) const { return {x*b.x,y*b.y,z*b.z}; } };
static float dot(V a, V b){ return a.x*b.x+a.y*b.y+a.z*b.z; } static V cross(V a, V b){ return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x}; } static V norm(V a){ float l=sqrtf(dot(a,a)); return l>0?a*(1/l):V{0,1,0}; }
struct Rng { u32 s; float f(){ s ^= s<<13; s ^= s>>17; s ^= s<<5; return (s>>8)*(1.f/16777216.f); } };
static u32 mix(u32 h){ h^=h>>16; h*=0x7feb352dU; h^=h>>15; h*=0x846ca68bU; h^=h>>16; return h?h:1; }
const int BX=8, BY=4, BZ=8, BN=(BX+1)*(BY+1)*(BZ+1);       // cells of a brick, probes of a brick (the outer ones are shared with the next brick)
struct Time { char name[16]; V dir, key; float basin[3]; float mist[3]; float pad; };
static int NT, EW=128, EH=64; static vector<Time> T; static vector<vector<V>> env; static vector<float> pos; static vector<u32> idx; static vector<uint8_t> tcol; static vector<u32> solidT, leafT, slot; static RTCScene all, solid; static float lin[256];
static V sky(int t, V d){ float u=(atan2f(d.z,d.x)*0.15915494f+0.5f)*EW-0.5f, v=(asinf(max(-1.f,min(1.f,d.y)))*0.31830989f+0.5f)*EH-0.5f; int i=(int)floorf(u), j=(int)floorf(v); float f=u-i, g=v-j; auto at=[&](int a,int b){ a=((a%EW)+EW)%EW; b=max(0,min(EH-1,b)); return env[t][b*EW+a]; }; return (at(i,j)*(1-f)+at(i+1,j)*f)*(1-g)+(at(i,j+1)*(1-f)+at(i+1,j+1)*f)*g; }
static V low(const Time& t, float y){ float k=0.75f/max(t.dir.y,0.02f), b=t.basin[0]*t.basin[2]*expf(-max(-.3f,min(40.f,(y-t.basin[1])/t.basin[2]))), m=t.mist[0]>0?t.mist[0]*t.mist[2]*expf(-max(-1.f,min(40.f,(y-t.mist[1])/t.mist[2]))):0; return {expf(-k*(.86f*b+m)),expf(-k*(b+m)),expf(-k*(1.26f*b+m))}; }
static bool blocked(V p, V d, Rng& r){ RTCRay q{}; q.org_x=p.x; q.org_y=p.y; q.org_z=p.z; q.dir_x=d.x; q.dir_y=d.y; q.dir_z=d.z; q.tnear=1e-3f; q.tfar=12000; q.mask=-1; rtcOccluded1(solid,&q); if(q.tfar<0) return true; if(leafT.empty()||r.f()<0.30f) return false; q.tnear=1e-3f; q.tfar=12000; q.mask=2; rtcOccluded1(all,&q); return q.tfar<0; }
// one path; adds what it brings to each time. returns 1 front of something, 2 back of something, 0 sky or ground
static int path(V p, V d, Rng& r, V* L, bool& under){
  V thr{1,1,1}; int first=0; under=false;
  for(int k=0,n=0;k<6&&n<24;n++){
    RTCRayHit h{}; h.ray.org_x=p.x; h.ray.org_y=p.y; h.ray.org_z=p.z; h.ray.dir_x=d.x; h.ray.dir_y=d.y; h.ray.dir_z=d.z; h.ray.tnear=1e-3f; h.ray.tfar=40000; h.ray.mask=-1; h.hit.geomID=RTC_INVALID_GEOMETRY_ID; rtcIntersect1(all,&h);
    if(h.hit.geomID==RTC_INVALID_GEOMETRY_ID){ for(int t=0;t<NT;t++) L[t]=L[t]+thr*sky(t,d); return first; }
    bool leaf=h.hit.geomID==1; V q=p+d*h.ray.tfar, N=norm({h.hit.Ng_x,h.hit.Ng_y,h.hit.Ng_z}); if(leaf&&r.f()<0.35f){ p=q+d*2e-3f; continue; }
    u32 tri=leaf?leafT[h.hit.primID]:solidT[h.hit.primID]; const uint8_t* c=&tcol[tri*4]; bool back=dot(N,d)>0; if(k==0&&!leaf){ bool ground=tri<slot[0]; if(c[3]==3) back=false; first=ground?0:back?2:1; if(ground&&back){ under=true; return 2; } if(back&&!ground) return 2; }
    if(dot(N,d)>0) N=N*-1; V alb{lin[c[0]],lin[c[1]],lin[c[2]]}; q=q+N*2e-3f;
    if(h.ray.tfar>1500){ float e=expf(-h.ray.tfar/22000); for(int t=0;t<NT;t++){ V a=d; a.y=max(a.y,0.02f); L[t]=L[t]+thr*sky(t,norm(a))*(1-e); } thr=thr*e; }      // air in front of far hills
    if(c[3]==2){ float cs=max(0.f,-dot(N,d)), F=.02f+.98f*powf(1-cs,5); if(r.f()<F){ d=d-N*(2*dot(N,d)); d.y=fabsf(d.y); p=q; k++; continue; } }
    for(int t=0;t<NT;t++){ if(T[t].key.y<=0) continue; float nl=dot(N,T[t].dir); if(leaf) nl=max(nl,.25f*fabsf(nl)); if(nl<=0||blocked(q,T[t].dir,r)) continue; L[t]=L[t]+thr*alb*T[t].key*low(T[t],q.y)*(nl*.31830989f); }
    thr=thr*alb; float m=max(thr.x,max(thr.y,thr.z)); if(m<.02f) return first; k++;
    float a=r.f()*6.2831853f, u=r.f(), s=sqrtf(u); V X=norm(fabsf(N.y)<.9f?cross(N,V{0,1,0}):cross(N,V{1,0,0})), Y=cross(N,X); d=norm(X*(s*cosf(a))+Y*(s*sinf(a))+N*sqrtf(1-u)); p=q; }
  return first;
}
static u32 e5(V c){ float m=max(c.x,max(c.y,c.z)); if(!(m>1e-7f)) return 0; int e=max(-16,(int)floorf(log2f(m))+1); float s=ldexpf(1.f,9-e); if((int)floorf(m*s+.5f)>=512){ e++; s*=.5f; } auto q=[&](float v){ return (u32)max(0,min(511,(int)floorf(v*s+.5f))); }; return q(c.x)|q(c.y)<<9|q(c.z)<<18|(u32)max(0,min(31,e+15))<<27; }
static u64 key(int x,int y,int z){ return (u64)(x+(1<<20))<<42|(u64)(y+(1<<20))<<21|(u64)(z+(1<<20)); }
#ifndef LIGHT_PREVIEW
int main(int ac, char** av){
  if(ac<10){ fprintf(stderr,"see the head of the file\n"); return 1; } string in=av[1], out=av[2]; float h=atof(av[3]), B[4]; for(int i=0;i<4;i++) B[i]=atof(av[4+i]); int spp=atoi(av[8]), th=atoi(av[9]); bool coarse=ac>10&&atoi(av[10]); for(int i=0;i<256;i++) lin[i]=(i/255.f)*(i/255.f);
  auto t0=chrono::steady_clock::now(); auto sec=[&]{ return chrono::duration<float>(chrono::steady_clock::now()-t0).count(); };
  { FILE* f=fopen((in+"/geo.bin").c_str(),"rb"); if(!f){ perror("geo.bin"); return 1; } u32 n[4]; if(fread(n,4,4,f)!=4) return 1; pos.resize((size_t)n[0]*3); idx.resize((size_t)n[1]*3); tcol.resize((size_t)n[1]*4); size_t g=fread(pos.data(),4,pos.size(),f)+fread(idx.data(),4,idx.size(),f)+fread(tcol.data(),1,tcol.size(),f); fclose(f); if(g!=pos.size()+idx.size()+tcol.size()){ fprintf(stderr,"geo.bin is short\n"); return 1; } slot.push_back(n[2]); }
  { FILE* f=fopen((in+"/sky.bin").c_str(),"rb"); if(!f){ perror("sky.bin"); return 1; } u32 n[4]; if(fread(n,4,4,f)!=4) return 1; NT=n[0]; EW=n[1]; EH=n[2]; T.resize(NT); env.resize(NT); for(int t=0;t<NT;t++){ if(fread(&T[t],sizeof(Time),1,f)!=1) return 1; env[t].resize(EW*EH); if(fread(env[t].data(),12,EW*EH,f)!=(size_t)EW*EH) return 1; } fclose(f); }
  size_t nt=idx.size()/3; for(size_t i=0;i<nt;i++) (tcol[i*4+3]==1?leafT:solidT).push_back(i);
  RTCDevice dev=rtcNewDevice(("threads="+to_string(th)).c_str()); auto mesh=[&](vector<u32>& L, unsigned mask){ RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE); rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,pos.data(),0,12,pos.size()/3); u32* q=(u32*)rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,12,L.size()); for(size_t i=0;i<L.size();i++) memcpy(q+i*3,&idx[(size_t)L[i]*3],12); rtcSetGeometryMask(g,mask); rtcCommitGeometry(g); return g; };
  pos.resize(pos.size()+4); RTCGeometry gs=mesh(solidT,1); all=rtcNewScene(dev); solid=rtcNewScene(dev); rtcAttachGeometryByID(all,gs,0); rtcAttachGeometryByID(solid,gs,0); if(!leafT.empty()) rtcAttachGeometryByID(all,mesh(leafT,2),1); rtcCommitScene(all); rtcCommitScene(solid); printf("%zu triangles, tree built %.1f s\n",nt,sec());
  // ---- bricks that touch a surface
  const float SX=h*BX, SY=h*BY, SZ=h*BZ; unordered_set<u64> want; vector<array<int,3>> bricks;
  if(coarse){ int i0=floorf(B[0]/SX), i1=ceilf(B[2]/SX), j0=floorf(B[1]/SZ), j1=ceilf(B[3]/SZ); for(int j=j0;j<j1;j++) for(int i=i0;i<i1;i++){ float lo=1e9,hi=-1e9; for(int k=0;k<25;k++){ RTCRayHit q{}; q.ray.org_x=(i+(k%5+.5f)/5)*SX; q.ray.org_z=(j+(k/5+.5f)/5)*SZ; q.ray.org_y=3000; q.ray.dir_y=-1; q.ray.tfar=4000; q.ray.mask=-1; q.hit.geomID=RTC_INVALID_GEOMETRY_ID; rtcIntersect1(solid,&q); if(q.hit.geomID!=RTC_INVALID_GEOMETRY_ID){ float y=3000-q.ray.tfar; lo=min(lo,y); hi=max(hi,y); } } if(hi<lo) continue; for(int k=floorf((lo-30)/SY);k<=floorf((hi+170)/SY);k++) bricks.push_back({i,k,j}); } }
  else { const float pad=h*1.05f; for(u32 i: solidT){ V a,b,c; auto g=[&](int k){ const float* q=&pos[(size_t)idx[(size_t)i*3+k]*3]; return V{q[0],q[1],q[2]}; }; a=g(0); b=g(1); c=g(2); if(max(a.x,max(b.x,c.x))<B[0]-SX||min(a.x,min(b.x,c.x))>B[2]+SX||max(a.z,max(b.z,c.z))<B[1]-SZ||min(a.z,min(b.z,c.z))>B[3]+SZ) continue;
      vector<array<V,3>> st{{a,b,c}}; while(!st.empty()){ auto [p,q,r]=st.back(); st.pop_back(); float l1=dot(p-q,p-q),l2=dot(q-r,q-r),l3=dot(r-p,r-p),m=max(l1,max(l2,l3)); if(m>SY*SY*1.0f){ if(m==l1){ V x=(p+q)*.5f; st.push_back({p,x,r}); st.push_back({x,q,r}); } else if(m==l2){ V x=(q+r)*.5f; st.push_back({p,q,x}); st.push_back({p,x,r}); } else { V x=(r+p)*.5f; st.push_back({p,q,x}); st.push_back({x,q,r}); } continue; }
        int x0=floorf((min(p.x,min(q.x,r.x))-pad)/SX),x1=floorf((max(p.x,max(q.x,r.x))+pad)/SX),y0=floorf((min(p.y,min(q.y,r.y))-pad*.4f)/SY),y1=floorf((max(p.y,max(q.y,r.y))+pad*1.6f)/SY),z0=floorf((min(p.z,min(q.z,r.z))-pad)/SZ),z1=floorf((max(p.z,max(q.z,r.z))+pad)/SZ);
        for(int z=z0;z<=z1;z++) for(int y=y0;y<=y1;y++) for(int x=x0;x<=x1;x++) if((x+1)*SX>B[0]&&x*SX<B[2]&&(z+1)*SZ>B[1]&&z*SZ<B[3]) want.insert(key(x,y,z)); } }
    for(u64 k: want) bricks.push_back({(int)(k>>42)-(1<<20),(int)(k>>21&0x1fffff)-(1<<20),(int)(k&0x1fffff)-(1<<20)}); }
  sort(bricks.begin(),bricks.end(),[](auto&a,auto&b){ return a[2]!=b[2]?a[2]<b[2]:a[0]!=b[0]?a[0]<b[0]:a[1]<b[1]; });
  unordered_map<u64,u32> id; vector<array<int,3>> pr; id.reserve(bricks.size()*300); for(auto&b: bricks) for(int z=0;z<=BZ;z++) for(int y=0;y<=BY;y++) for(int x=0;x<=BX;x++){ int X=b[0]*BX+x,Y=b[1]*BY+y,Z=b[2]*BZ+z; if(id.emplace(key(X,Y,Z),pr.size()).second) pr.push_back({X,Y,Z}); }
  size_t N=pr.size(); printf("%zu bricks, %zu probes, %d rays each, %d times\n",bricks.size(),N,spp,NT); fflush(stdout);
  vector<float> val(N*NT*18); vector<uint8_t> ok(N); atomic<size_t> next{0}; vector<V> fib(spp); for(int i=0;i<spp;i++){ float y=1-2*(i+.5f)/spp, r=sqrtf(1-y*y), a=i*2.39996323f; fib[i]={r*cosf(a),y,r*sinf(a)}; }
  auto work=[&]{ vector<V> L(NT); for(;;){ size_t a=next.fetch_add(256); if(a>=N) break; if((a&0x3ffff)==0&&a){ printf("  %zu of %zu, %.0f s\n",a,N,sec()); fflush(stdout); } for(size_t i=a;i<min(N,a+256);i++){ auto& q=pr[i]; V P{q[0]*h,q[1]*h,q[2]*h}; Rng r{mix(q[0]*73856093u^q[1]*19349663u^q[2]*83492791u)}; r.f(); 
      V n=norm({r.f()*2-1,r.f()*2-1,r.f()*2-1}), X=norm(cross(n,fabsf(n.y)<.9f?V{0,1,0}:V{1,0,0})), Y=cross(n,X); float* o=&val[i*NT*18]; int back=0,seen=0; bool dead=false;
      for(int s=0;s<spp;s++){ V f=fib[s], d=X*f.x+n*f.y+Y*f.z; fill(L.begin(),L.end(),V{0,0,0}); bool under; int w=path(P,d,r,L.data(),under); if(under){ dead=true; break; } if(w==2) back++; else if(w==1||d.y>0) seen++; const float ax[6]={max(0.f,d.x),max(0.f,-d.x),max(0.f,d.y),max(0.f,-d.y),max(0.f,d.z),max(0.f,-d.z)}; for(int t=0;t<NT;t++) for(int k=0;k<6;k++) if(ax[k]>0){ o[t*18+k*3]+=L[t].x*ax[k]; o[t*18+k*3+1]+=L[t].y*ax[k]; o[t*18+k*3+2]+=L[t].z*ax[k]; } if(s==31&&back>12){ dead=true; break; } }
      ok[i]=!dead&&back<=spp*.13f; float k=4*3.14159265f/spp; for(int j=0;j<NT*18;j++) o[j]=ok[i]?o[j]*k:0; } } };
  { vector<thread> w; for(int i=0;i<th;i++) w.emplace_back(work); for(auto& t: w) t.join(); } size_t good=0; for(auto v: ok) good+=v; printf("traced in %.0f s, %zu probes stand in the open\n",sec(),good);
  // ---- probes inside houses take the light of their open neighbours, so that a wall never reads darkness from behind itself; then a light smoothing among open neighbours
  const int D6[6][3]={{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}}; auto nb=[&](size_t i,int k)->long{ auto it=id.find(key(pr[i][0]+D6[k][0],pr[i][1]+D6[k][1],pr[i][2]+D6[k][2])); return it==id.end()?-1:(long)it->second; };
  { vector<float> v2=val; for(size_t i=0;i<N;i++) if(ok[i]){ float w=2; vector<long> L; for(int k=0;k<6;k++){ long j=nb(i,k); if(j>=0&&ok[j]) L.push_back(j); } for(int c=0;c<NT*18;c++){ float s=val[i*NT*18+c]*w; for(long j: L) s+=val[j*NT*18+c]*.35f; v2[i*NT*18+c]=s/(w+.35f*L.size()); } } val.swap(v2); }
  for(int pass=0;pass<6;pass++){ vector<uint8_t> o2=ok; size_t c0=0; for(size_t i=0;i<N;i++) if(!ok[i]){ int n=0; float* o=&val[i*NT*18]; for(int k=0;k<6;k++){ if(pass<4&&(k==2)) continue; long j=nb(i,k); if(j<0||!ok[j]) continue; for(int c=0;c<NT*18;c++) o[c]=(n?o[c]:0)+val[j*NT*18+c]; n++; } if(n){ for(int c=0;c<NT*18;c++) o[c]/=n; o2[i]=1; c0++; } } ok.swap(o2); if(!c0) break; }
  // ---- write: light.json (where each brick stands), <time>.bin (6 x 405 packed colours a brick)
  vector<size_t> keepB; for(size_t b=0;b<bricks.size();b++){ bool any=false; for(int z=0;z<=BZ&&!any;z++) for(int y=0;y<=BY&&!any;y++) for(int x=0;x<=BX;x++) if(ok[id[key(bricks[b][0]*BX+x,bricks[b][1]*BY+y,bricks[b][2]*BZ+z)]]){ any=true; break; } if(any) keepB.push_back(b); }
  string tag=coarse?"air":"near"; { FILE* f=fopen((out+"/"+tag+".bricks").c_str(),"wb"); for(size_t b: keepB){ int16_t v[4]={(int16_t)bricks[b][0],(int16_t)bricks[b][1],(int16_t)bricks[b][2],0}; fwrite(v,2,4,f); } fclose(f); }
  { FILE* f=fopen((out+"/"+tag+".json").c_str(),"w"); fprintf(f,"{\"cell\":%g,\"bricks\":%zu,\"rays\":%d,\"times\":[",h,keepB.size(),spp); for(int t=0;t<NT;t++) fprintf(f,"%s\"%s\"",t?",":"",T[t].name); fprintf(f,"]}"); fclose(f); }
  for(int t=0;t<NT;t++){ FILE* f=fopen((out+"/"+tag+"."+T[t].name+".bin").c_str(),"wb"); vector<u32> o(BN*6); for(size_t b: keepB){ for(int k=0;k<6;k++) for(int z=0,c=0;z<=BZ;z++) for(int y=0;y<=BY;y++) for(int x=0;x<=BX;x++,c++){ u32 i=id[key(bricks[b][0]*BX+x,bricks[b][1]*BY+y,bricks[b][2]*BZ+z)]; float* v=&val[(size_t)i*NT*18+t*18+k*3]; o[k*BN+c]=e5({v[0],v[1],v[2]}); } fwrite(o.data(),4,o.size(),f); } fclose(f); }
  printf("%zu bricks written, %.1f MB a time, %.0f s in all\n",keepB.size(),keepB.size()*BN*24/1e6,sec()); return 0;
}
#endif
