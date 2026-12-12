// CPU orthographic rasterizer for the two Naiwa Hub model turntables.
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;

extern "C" void draw(int n, int faces, const float *xyz, const float *uv,
                     const int *indices, const unsigned char *tex, int w, int h,
                     int width, unsigned char *out) {
    vector<float> depth(width*width,-100);
    for(int f=0;f<faces;++f){
        int ia=indices[f*3],ib=indices[f*3+1],ic=indices[f*3+2];
        auto a=xyz+ia*4,b=xyz+ib*4,c=xyz+ic*4;
        int x0=max(0,(int)floor(min({a[0],b[0],c[0]})));
        int x1=min(width-1,(int)ceil(max({a[0],b[0],c[0]})));
        int y0=max(0,(int)floor(min({a[1],b[1],c[1]})));
        int y1=min(width-1,(int)ceil(max({a[1],b[1],c[1]})));
        float det=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
        if(fabs(det)<1e-6f) continue;
        for(int y=y0;y<=y1;y++) for(int x=x0;x<=x1;x++){
            float dx=x+.5f-c[0],dy=y+.5f-c[1];
            float u=((b[1]-c[1])*dx+(c[0]-b[0])*dy)/det;
            float v=((c[1]-a[1])*dx+(a[0]-c[0])*dy)/det;
            float t=1-u-v;
            if(min({u,v,t}) < -.00001f) continue;
            int k=y*width+x;
            float z=a[2]*u+b[2]*v+c[2]*t;
            if(z<=depth[k]) continue;
            depth[k]=z;
            auto sample=[&](int i){return u*uv[2*ia+i]+v*uv[2*ib+i]+t*uv[2*ic+i];};
            int tx=clamp(int(sample(0)*w),0,w-1),ty=clamp(int(sample(1)*h),0,h-1);
            float light=a[3]*u+b[3]*v+c[3]*t;
            for(int j=0;j<3;j++) out[k*4+j]=clamp(int(tex[(ty*w+tx)*3+j]*light),0,255);
            out[k*4+3]=255;
        }
    }
}
