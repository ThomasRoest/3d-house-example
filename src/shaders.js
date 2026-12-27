// All surface shading lives here: one "uber" material for baked + sunlit surfaces, plus glass, water, sky, fire.
// Conventions: world space is three.js y-up metres; baked light is stored as E/pi so  diffuse = albedo * baked.

export const common = /* glsl */`
precision highp float; precision highp int; precision highp sampler2DShadow;
#define PI 3.14159265
float sq(float x){ return x*x; }
float lum(vec3 c){ return dot(c, vec3(.2126,.7152,.0722)); }
float ign(vec2 p){ return fract(52.9829189*fract(dot(p, vec2(.06711056,.00583715)))); }
float hash(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*noise(p); p=p*2.03+17.1; a*=.5; } return s; }
`;

export const sunLib = /* glsl */`
uniform vec3 uSunDir, uSunCol; uniform float uSunR;
uniform highp sampler2DShadow sShadow0, sShadow1; uniform highp sampler2D sDepth0;
uniform mat4 uShMat0, uShMat1; uniform float uJit; uniform vec4 uShInfo; // texel0, metres0, range0, texel1
float vJ=.5;
vec2 vogel(int i, float n, float phi){ float r=sqrt((float(i)+vJ)/n), t=float(i)*2.39996323+phi; return vec2(cos(t),sin(t))*r; }
float sunShadow(vec3 p, vec3 n){
  float nl = clamp(dot(n,uSunDir),0.,1.);
  vec3 q = p + n*(.012+.03*(1.-nl)) + uSunDir*.01; vec3 c=(uShMat0*vec4(q,1.)).xyz; float phi=ign(gl_FragCoord.xy+5.588238*uJit)*6.2831853; vJ=ign(gl_FragCoord.yx+vec2(47.,17.)+7.23*uJit);
  if(all(lessThan(abs(c.xy-.5),vec2(.495)))){
    // PCSS: find blockers, turn their distance into a penumbra
    // depth slope of the receiving plane in shadow space, so a wide kernel never shadows a tilted surface with itself
    mat4 T=transpose(uShMat0); vec3 A=T[0].xyz, B=T[1].xyz, W=T[2].xyz; float nd=dot(n,W)/dot(W,W); vec2 sl=nd<0.?-vec2(dot(n,A)/dot(A,A),dot(n,B)/dot(B,B))/min(nd,-1e-6):vec2(0.); float sm=6.*uShInfo.y/uShInfo.z; sl*=min(1.,sm/max(length(sl),1e-6));
    float sr=.16/uShInfo.y, zb=0., nb=0.;
    for(int i=0;i<BLOCK_N;i++){ vec2 e=vogel(i,float(BLOCK_N),phi)*sr; float d=textureLod(sDepth0, c.xy+e, 0.).r; if(d<c.z+dot(sl,e)-.0002){ zb+=d; nb+=1.; } }
    if(nb<.5) return 1.; float zm=zb/nb; if(nb>float(BLOCK_N)-.5 && (c.z-zm)*uShInfo.z*uSunR<.05) return 0.;
    float w=clamp((c.z-zb/nb)*uShInfo.z*uSunR, .010, .13)/uShInfo.y, s=0.; w=max(w,uShInfo.x*1.3);
    for(int i=0;i<PCF_N;i++){ vec2 e=vogel(i,float(PCF_N),phi+1.7)*w; s+=texture(sShadow0, vec3(c.xy+e, c.z+dot(sl,e)-.00006)); }
    return s/float(PCF_N);
  }
  c=(uShMat1*vec4(p+n*.12+uSunDir*.05,1.)).xyz; if(any(greaterThan(abs(c.xy-.5),vec2(.498)))) return 1.;
  float s=0.; for(int i=0;i<5;i++) s+=texture(sShadow1, vec3(c.xy+vogel(i,5.,phi)*uShInfo.w*2., c.z-.0006)); return s*.2;
}`;

export const uberVert = /* glsl */`
in vec3 aTint; in vec4 aNrm;
#ifdef VC
in vec3 aL0, aL1, aL2, aL3; uniform float uLMax[4]; uniform vec3 uLCol[4]; centroid out vec3 vL;
#endif
#ifdef LM
in vec2 aLm; centroid out vec2 vLm;
#endif
#ifdef INST
in vec3 iTint, iLight; out vec3 vIL;
#endif
uniform vec3 uPLo, uPEx; uniform vec2 uULo, uUEx; uniform float uTime; uniform float uWind; uniform vec4 uClip;
out vec3 vP, vN, vT; out vec2 vUv;
void main(){
  vec3 p=uPLo+position*uPEx, n=normalize(aNrm.xyz); vUv=uULo+uv*uUEx; vT=aTint*aTint*4.;
  #ifdef INST
    mat4 im=modelMatrix*instanceMatrix; vIL=iLight; vT*=iTint;
    #ifdef LEAF
      vec3 o=im[3].xyz; float ph=dot(o.xz,vec2(.31,.27)); float h=max(p.y,0.);
      float amp=WINDAMP*(.6+.4*sin(uTime*.37+ph))*uWind;
      p.x+=amp*h*(sin(uTime*1.1+ph+h*.25)*.6+.4*sin(uTime*2.3+ph*2.+p.z)); p.z+=amp*h*(cos(uTime*.9+ph*1.3+h*.2)*.6+.3*sin(uTime*2.9+p.x*1.5));
      p+=n*sin(uTime*3.1+dot(p,vec3(2.1,1.7,2.6))+ph)*FLUTTER*uWind;
    #endif
    vec4 w=im*vec4(p,1.); vN=normalize(mat3(im)*n);
  #else
    vec4 w=modelMatrix*vec4(p,1.); vN=normalize(mat3(modelMatrix)*n);
  #endif
  vP=w.xyz;
  #ifdef VC
    vL=aL0*aL0*aL0*uLMax[0]*uLCol[0]+aL1*aL1*aL1*uLMax[1]*uLCol[1]+aL2*aL2*aL2*uLMax[2]*uLCol[2]+aL3*aL3*aL3*uLMax[3]*uLCol[3];
  #endif
  #ifdef LM
    vLm=aLm;
  #endif
  gl_Position=projectionMatrix*viewMatrix*w;
}`;

export const uberFrag = /* glsl */`
in vec3 vP, vN, vT; in vec2 vUv; out vec4 o;
#ifdef VC
centroid in vec3 vL;
#endif
#ifdef LM
centroid in vec2 vLm; uniform sampler2D tLM;
#endif
#ifdef INST
in vec3 vIL;
#endif
uniform sampler2D tC, tN, tR; uniform vec3 uCol; uniform vec4 uPar; /* rough, metal, normal, trans */ uniform vec3 uGlow, uSheen; uniform float uLampK, uProbe, uCoat;
uniform samplerCube tEnv, tEnv2; uniform vec3 uEPos, uELo, uEHi; uniform float uEBox; uniform vec2 uELod; uniform vec3 uFog; uniform float uFogK; uniform vec4 uClip;
uniform vec4 uFire[2]; uniform vec3 uFireC; uniform float uDebug, uGain;
vec3 envDir(vec3 r){
  if(uEBox<.5) return r;
  vec3 a=(uEHi-vP)/r, b=(uELo-vP)/r, m=max(a,b); float t=max(min(min(m.x,m.y),m.z),0.); return vP+r*t-uEPos;
}
vec3 envL(vec3 r, float rough){
  float l=rough*(2.-rough);
  #ifdef TWOENV
    if(vP.z<-6.5) return textureLod(tEnv2, r, l*(log2(float(textureSize(tEnv2,0).x))-3.)).rgb;
  #endif
  return textureLod(tEnv, r, l*(log2(float(textureSize(tEnv,0).x))-3.)).rgb;
}
vec2 dfg(float r, float nv){ vec4 c0=vec4(-1.,-.0275,-.572,.022), c1=vec4(1.,.0425,1.04,-.04), q=r*c0+c1; float a=min(q.x*q.x,exp2(-9.28*nv))*q.x+q.y; return vec2(-1.04,1.04)*a+q.zw; }
float ggx(float a2, float nh){ float d=nh*nh*(a2-1.)+1.; return a2/(PI*d*d); }
float vis(float a2, float nl, float nv){ return .5/max(nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2),1e-4); }
void main(){
  if(uClip.w>.5 && vP.y<uClip.x) discard;
  vec3 V=normalize(cameraPosition-vP), Ng=normalize(vN); vec2 uv_=vUv;
  #ifdef DOUBLE
    if(!gl_FrontFacing) Ng=-Ng;
  #endif
  vec4 tx=vec4(1.);
  #ifdef MAP
    tx=texture(tC,uv_);
  #endif
  float alpha=1.;
  #ifdef LEAF
    ivec2 ts=textureSize(tC,0); vec2 dx=dFdx(uv_*vec2(ts)), dy=dFdy(uv_*vec2(ts)); float mip=max(0.,.5*log2(max(dot(dx,dx),dot(dy,dy))));
    float a=tx.a*(1.+mip*.22); alpha=clamp((a-.45)/max(fwidth(a),1e-4)+.5,0.,1.); if(alpha<(uProbe>.5?.5:A2C)) discard;
  #endif
  vec3 alb=tx.rgb*uCol*vT;
  #ifdef LEAF
    alb=mix(vec3(lum(alb)),alb,.84)*vec3(1.20,1.10,.86);
  #endif
  float rough=uPar.x, metal=uPar.y, ao=1.;
  #ifdef RMAP
    vec3 rm=texture(tR,uv_).rgb; ao=rm.r; rough*=rm.g; metal*=mix(1.,rm.b,step(.02,rm.b));
  #endif
  vec3 N=Ng;
  #ifdef NMAP
    vec3 nm=texture(tN,uv_).xyz*2.-1.; nm.xy*=uPar.z;
    vec3 q0=dFdx(vP), q1=dFdy(vP); vec2 s0=dFdx(uv_), s1=dFdy(uv_); vec3 q1p=cross(q1,Ng), q0p=cross(Ng,q0), T=q1p*s0.x+q0p*s1.x, B=q1p*s0.y+q0p*s1.y; float det=max(dot(T,T),dot(B,B)), sc=det==0.?0.:inversesqrt(det);
    if(!gl_FrontFacing) sc=-sc;
    N=normalize(T*nm.x*sc+B*nm.y*sc+Ng*nm.z);
    float var=dot(fwidth(N),fwidth(N)); rough=sqrt(clamp(rough*rough+min(var*.35,.12),0.,1.));   // specular AA
  #endif
  #ifdef TILES
    vec2 g=fract(vUv/TILES), ed=min(g,1.-g)*TILES; vec2 fw=fwidth(vUv)*.7; float gr=min(smoothstep(.0010,.0030+fw.x*1.5,ed.x+fw.x*.5),smoothstep(.0010,.0030+fw.y*1.5,ed.y+fw.y*.5)); gr=mix(gr,.94,clamp(max(fw.x,fw.y)*60.-.4,0.,1.)); vec2 id=floor(vUv/TILES); alb*=mix(.62,.93+.12*hash(id),gr); rough=mix(.85,rough,gr); vec2 e=(g-.5)*2.; N=normalize(N+ (abs(Ng.y)>.5?vec3(1,0,0):abs(Ng.x)>.5?vec3(0,0,1):vec3(1,0,0))*(hash(id+3.)-.5)*.02);
  #endif
  #ifdef WET
    float wn=fbm(vP.xz*.42+3.7)+.35*fbm(vP.xz*2.1); float wet=smoothstep(.70,.86,wn)*WET*step(.9,Ng.y); float pud=wet*smoothstep(.45,.9,wn*ao);
    alb*=1.-.42*wet; rough=mix(rough,.10,wet*.92); N=normalize(mix(N,Ng,pud*.85));
  #endif
  rough=clamp(rough,.045,1.); if(dot(N,V)<.02) N=normalize(N+V*(.02-dot(N,V)));
  // ---- baked light
  vec3 L;
  #ifdef VC
    L=vL;
  #elif defined(LM)
    L=texture(tLM,vLm).rgb;
  #elif defined(INST)
    L=vIL*(.62+.38*N.y);
  #else
    L=envL(Ng,1.);
  #endif
  L=max(L,vec3(0.))*uGain; vec3 eg=envL(Ng,1.); float lg=lum(eg);
  #ifdef NMAP
    L*=clamp(lum(envL(N,1.))/max(lg,1e-4), .55, 1.5)*mix(1.,clamp(dot(N,Ng)*1.35-.35,0.,1.),.5);
  #endif
  for(int i=0;i<2;i++){ vec3 d=uFire[i].xyz-vP; float r2=dot(d,d); if(r2<30.) L=max(L+uFireC*uFire[i].w*max(dot(N,normalize(d)),0.)/(r2+.15)*sq(clamp(1.-r2/30.,0.,1.)), L*.5); }
  // ---- sun
  float nl=dot(N,uSunDir), ngl=dot(Ng,uSunDir), sh=0.; vec3 S=vec3(0.), sp=vec3(0.);
  float tr=uPar.w; bool lit=lum(uSunCol)>1e-4;
  if(lit && (ngl>0.||tr>0.)) sh=sunShadow(vP, ngl>0.?Ng:-Ng);
  if(ngl>0.) S=uSunCol*sh*clamp(nl,0.,1.)*smoothstep(0.,.08,ngl);
  vec3 diff=alb*(1.-metal), F0=mix(vec3(.04),alb,metal), col=diff*(L*ao+S/PI);
  float nv=clamp(dot(N,V),.02,1.), a2=sq(rough*rough);
  if(tr>0.){ // light coming through leaves, curtains, shades
    #ifdef LEAF
      vec3 tc=alb*vec3(1.25,1.22,.55); float back=clamp(-ngl,0.,1.)+.18; col+=tc*tr*uSunCol*sh*back*(.55+.9*pow(clamp(dot(-V,uSunDir),0.,1.),4.))/PI;
      col+=tc*tr*L*.30;
    #else
      col+=alb*tr*uSunCol*sh*clamp(-ngl,0.,1.)/PI*.8; col+=alb*tr*envL(-Ng,1.)*.5;
    #endif
  }
  // ---- specular
  vec3 R=reflect(-V,N); R=mix(R,N,sq(sq(rough))); vec2 ab=dfg(rough,nv); vec3 Fs=F0*ab.x+ab.y;
  float occ=clamp(lum(L)/max(lg,1e-4)*1.15,0.,1.); occ=mix(occ,1.,.12); occ*=mix(1.,ao,.8);
  #ifdef LEAF
    Fs*=.45;
  #endif
  #ifdef MATTE   // oiled frames and blackened steel: they straddle two rooms, so their reflections are kept faint
    Fs*=MATTE;
  #endif
  vec3 spec=vec3(0.);
  if(uProbe<.5) spec=envL(envDir(R),rough)*Fs*occ; else spec=eg*Fs;
  if(ngl>0.&&sh>0.){ vec3 H=normalize(V+uSunDir); float nh=clamp(dot(N,H),0.,1.), vh=clamp(dot(V,H),0.,1.), a=max(a2,.0004); sp=uSunCol*sh*clamp(nl,0.,1.)*ggx(a,nh)*vis(a,clamp(nl,0.,1.),nv)*(F0+(1.-F0)*pow(1.-vh,5.)); spec+=min(sp,vec3(10.)); }
  col+=spec;
  #ifdef SHEEN
    float f=pow(1.-nv,2.6); col+=uSheen*f*(L*.75+S/PI*.6);
  #endif
  #ifdef COAT
    float nvc=clamp(dot(Ng,V),.02,1.), Fc=.04+.96*pow(1.-nvc,5.); vec3 Rc=reflect(-V,Ng); vec3 cc=uProbe<.5?envL(envDir(Rc),.05)*mix(occ,1.,.35):eg;
    if(ngl>0.){ vec3 H=normalize(V+uSunDir); float nh=clamp(dot(Ng,H),0.,1.); cc+=min(uSunCol*sh*ngl*ggx(.00006,nh)*.25,vec3(60.)); }
    col=col*(1.-Fc*uCoat)+cc*Fc*uCoat;
  #endif
  #ifdef GLOW
    float gn=.55+.45*pow(clamp(dot(Ng,V),0.,1.),.7); col+=uGlow*uLampK*gn*mix(vec3(1.),tx.rgb*1.3,.6);
  #endif
  float fd=length(vP-cameraPosition), fg=1.-exp(-max(fd-14.,0.)*uFogK); col=mix(col,uFog,fg);
  o=vec4(min(col,vec3(40.)),alpha);
  if(uDebug>0.) o=vec4(uDebug<1.5?L:uDebug<2.5?alb:uDebug<3.5?N*.5+.5:vec3(sh),alpha);
}`;

export const depthFrag = /* glsl */`
in vec2 vUv; uniform sampler2D tC; layout(location=0) out vec4 o;
void main(){
  #ifdef LEAF
    if(texture(tC,vUv).a<.42) discard;
  #endif
  o=vec4(gl_FragCoord.z,0.,0.,1.);
}`;

export const glassFrag = /* glsl */`
in vec3 vP, vN, vT; in vec2 vUv; out vec4 o; uniform samplerCube tGEnv; uniform vec3 uGPos, uGLo, uGHi; uniform float uGBox, uProbe, uTintA; uniform vec3 uCol, uFog; uniform vec2 uELod; uniform vec4 uClip;
void main(){
  if(uClip.w>.5 && vP.y<uClip.x) discard;
  vec3 V=normalize(cameraPosition-vP), N=normalize(vN); if(dot(N,V)<0.) N=-N; float nv=clamp(dot(N,V),0.,1.);
  #ifdef PANE   // float glass is never perfectly flat: a slow wobble in the reflections
    vec2 q=vec2(vP.x+vP.z,vP.y); N=normalize(N+.0035*vec3(sin(q.x*2.1+q.y*1.3),sin(q.y*1.7+q.x*.6),cos(q.x*1.9-q.y)));
  #endif
  float F=.04+.96*pow(1.-nv,5.); F=2.*F/(1.+F); vec3 R=reflect(-V,N);
  if(uGBox>.5){ vec3 a=(uGHi-vP)/R, b=(uGLo-vP)/R, m=max(a,b); R=vP+R*max(min(min(m.x,m.y),m.z),0.)-uGPos; }
  vec3 e=uProbe>.5?vec3(0.):textureLod(tGEnv,R,.55).rgb; float s=0.;
  if(lum(uSunCol)>1e-4){ float nh=clamp(dot(N,normalize(V+uSunDir)),0.,1.); s=pow(nh,4000.)*200.*F; }
  if(uGBox>.5) F*=.45;   // from inside, daylight washes the room's reflection out
  float ab=uTintA; o=vec4(e*F*.85+uCol*ab*.02+min(uSunCol*s,vec3(30.)), 1.-(1.-F)*(1.-ab));
}`;

export const waterVert = /* glsl */`out vec3 vP; out vec4 vC; uniform mat4 uMirror; void main(){ vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; vC=uMirror*w; gl_Position=projectionMatrix*viewMatrix*w; }`;
export const waterFrag = /* glsl */`
in vec3 vP; in vec4 vC; out vec4 o; uniform sampler2D tMir; uniform samplerCube tGEnv; uniform float uTime, uHasMir, uProbe; uniform vec4 uPool; uniform float uBottom; uniform vec3 uWaterL; uniform vec2 uELod;
vec2 rip(vec2 p){ float t=uTime; vec2 g=vec2(0.); for(int i=0;i<5;i++){ float a=float(i)*1.9+.4, k=2.3+float(i)*2.1; vec2 d=vec2(cos(a),sin(a)); g+=d*cos(dot(p,d)*k+t*(.55+.22*float(i))+float(i)*2.)*(.0052/(1.+float(i)*.35)); } vec2 q=p*1.6+t*.05; g+=(vec2(noise(q+.1)-noise(q-.1),noise(q.yx+4.1)-noise(q.yx+3.9)))*.016; return g; }
void main(){
  vec3 V=normalize(cameraPosition-vP); vec2 g=rip(vP.xz); vec3 N=normalize(vec3(-g.x,1.,-g.y)); float nv=clamp(dot(N,V),.02,1.), F=.02+.80*pow(1.-nv,5.);
  vec2 s=vC.xy/vC.w*.5+.5; vec3 R=reflect(-V,N); R.y=abs(R.y); vec3 r=vec3(.72,.78,.74)*(uProbe>.5?vec3(.1):uHasMir>.5?texture(tMir,clamp(s+g*vec2(1.6,2.4),.002,.998)).rgb:textureLod(tGEnv,R,.0).rgb);
  // refracted ray to the pool box -> absorption
  vec3 T=refract(-V,N,.752); vec3 lo=vec3(uPool.x,uBottom,uPool.y), hi=vec3(uPool.z,vP.y+.01,uPool.w), m=max((hi-vP)/T,(lo-vP)/T); float d=max(min(min(m.x,m.y),m.z),0.);
  float a=1.-exp(-d*1.9); vec3 body=vec3(.0035,.0125,.0095)*uWaterL;
  float sh=sunShadow(vP,vec3(0,1,0)); float nh=clamp(dot(N,normalize(V+uSunDir)),0.,1.); vec3 sp=uSunCol*sh*pow(nh,1600.)*60.*F;
  o=vec4(r*F+(1.-F)*a*body+min(sp,vec3(30.)), F+(1.-F)*a);
}`;

export const skyFrag = /* glsl */`
in vec3 vD; out vec4 o; uniform sampler2D tSky; uniform vec3 uSkyCol, uZen, uHor, uSunGlow, uSunDir; uniform float uNight, uTime, uSkyMix;
void main(){
  vec3 d=normalize(vD); vec2 uv=vec2(-atan(-d.z,d.x)/(2.*PI)+.5, asin(clamp(d.y,-1.,1.))/PI+.5);
  vec3 t=textureGrad(tSky,uv,vec2(.0003,0.),vec2(0.,.0006)).rgb; float l=lum(t); vec3 grad=mix(uHor,uZen,pow(clamp(d.y,0.,1.),.55));
  vec3 c=mix(t,vec3(1.)*mix(l,.78,.35),.28)*mix(vec3(1.),grad,uSkyMix)*uSkyCol; float sd=clamp(dot(d,uSunDir),0.,1.); c+=uSunGlow*(pow(sd,6.)*.35+pow(sd,60.)*.8+pow(sd,2500.)*30.*step(uNight,.5));
  if(uNight>0.){ vec2 q=uv*vec2(900.,450.); vec2 i=floor(q); float h=hash(i); vec2 f=fract(q)-.5-(vec2(hash(i+7.),hash(i+9.))-.5)*.7; c+=uNight*step(.985,h)*smoothstep(.12,.0,length(f))*vec3(.8,.9,1.)*.10*(1.-smoothstep(.25,.6,l))*(.6+.4*sin(uTime*2.+h*900.)); float m=smoothstep(.99965,.99975,dot(d,uSunDir)); c+=uNight*(m*vec3(1.,.95,.85)*.9+pow(sd,300.)*.02); }
  if(d.y<0.) c=mix(c,uHor*uSkyCol*.12,smoothstep(0.,-.05,d.y));
  c=mix(c,uSkyCol*vec3(.0045,.0036,.0028),smoothstep(-.05,-.14,d.y));   // bare earth, seen through the open joints between slabs
  o=vec4(c,1.);
}`;
export const skyVert = `out vec3 vD; void main(){ vD=position; vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.); gl_Position=p.xyww; }`;

export const fireVert = `out vec2 vU; uniform vec3 uC; uniform vec2 uS; void main(){ vU=uv; vec3 f=normalize(vec3(cameraPosition.x-uC.x,0.,cameraPosition.z-uC.z)); vec3 r=vec3(f.z,0.,-f.x); vec3 p=uC+r*(uv.x-.5)*uS.x+vec3(0.,uv.y*uS.y,0.)+f*.02; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }`;
export const fireFrag = /* glsl */`
in vec2 vU; out vec4 o; uniform float uTime, uSeed, uFireK;
void main(){
  vec2 p=vec2((vU.x-.5)*2.,vU.y); float t=uTime*1.15+uSeed; float w=fbm(vec2(p.x*2.2+uSeed,p.y*2.-t*1.9))-.5; p.x+=w*.75*p.y+(noise(vec2(t*.7,p.y*2.))-.5)*.22*p.y;
  float n=fbm(vec2(p.x*3.4+uSeed*3.,p.y*1.9-t*2.3)), tongues=.55+.45*noise(vec2(p.x*3.1+uSeed*7.,t*.9)); float edge=1.-smoothstep(.0,.95,abs(p.x)*(1.0+p.y*.9)); float h=p.y/(tongues*(.35+.65*edge)); float f=clamp((1.-h)*1.6*edge+(n-.55)*1.5,0.,1.); f*=smoothstep(.0,.05,p.y);
  float core=pow(f,1.7); vec3 c=mix(vec3(1.,.16,.02),vec3(1.,.52,.12),smoothstep(.1,.55,core)); c=mix(c,vec3(1.,.82,.45),smoothstep(.5,1.,core)); vec2 q=vec2(vU.x*26.,vU.y*20.-uTime*3.); float s=step(.985,hash(floor(q)))*smoothstep(.25,.0,length(fract(q)-.5))*(1.-vU.y)*edge;
  o=vec4((c*core*5.5+vec3(1.,.4,.08)*s*4.)*uFireK, core*.5);
}`;

export const quadVert = `out vec2 vU; void main(){ vU=uv; gl_Position=vec4(position.xy,0.,1.); }`;
export const composeFrag = `precision highp float; in vec2 vU; out vec4 o; uniform sampler2D t0,t1,t2,t3; uniform vec3 uLCol[4]; void main(){ o=vec4(texture(t0,vU).rgb*uLCol[0]+texture(t1,vU).rgb*uLCol[1]+texture(t2,vU).rgb*uLCol[2]+texture(t3,vU).rgb*uLCol[3],1.); }`;
export const downFrag = `precision highp float; in vec2 vU; out vec4 o; uniform sampler2D tI; uniform vec2 uPx; uniform float uFirst;
vec3 s(vec2 d){ vec3 c=texture(tI,vU+d*uPx).rgb; c=min(max(c,0.),vec3(60.)); return uFirst>.5?c/(1.+max(c.r,max(c.g,c.b))*.25):c; }
void main(){ vec3 c=s(vec2(0.))*.125+(s(vec2(-1,-1))+s(vec2(1,-1))+s(vec2(-1,1))+s(vec2(1,1)))*.125+(s(vec2(-2,0))+s(vec2(2,0))+s(vec2(0,2))+s(vec2(0,-2)))*.0625+(s(vec2(-2,-2))+s(vec2(2,-2))+s(vec2(-2,2))+s(vec2(2,2)))*.03125; o=vec4(uFirst>.5?c/(1.-min(max(c.r,max(c.g,c.b))*.25,.9)):c,1.); }`;
export const upFrag = `precision highp float; in vec2 vU; out vec4 o; uniform sampler2D tI,tB; uniform vec2 uPx; uniform float uK; void main(){ vec3 c=vec3(0.); for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++) c+=texture(tI,vU+vec2(x,y)*uPx).rgb*float((2-abs(x))*(2-abs(y))); o=vec4(mix(texture(tB,vU).rgb,c/16.,uK),1.); }`;
export const accFrag = `precision highp float; in vec2 vU; out vec4 o; uniform highp sampler2D tI,tB; uniform float uK; void main(){ ivec2 p=ivec2(gl_FragCoord.xy), m=textureSize(tI,0)-1; vec4 a=min(texelFetch(tI,p,0),vec4(60.)), b=texelFetch(tB,p,0); if(a.r!=a.r||a.g!=a.g||a.b!=a.b) a=vec4(0.); float h=0.; for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++) if(x!=0||y!=0){ vec3 q=texelFetch(tI,clamp(p+ivec2(x,y),ivec2(0),m),0).rgb; float l=dot(q,vec3(.3,.6,.1)); h=max(h,l); } float s=0.; for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++) if(x!=0||y!=0){ float l=dot(texelFetch(tI,clamp(p+ivec2(x,y),ivec2(0),m),0).rgb,vec3(.3,.6,.1)); s+=min(l,60.); } s=(s-min(h,60.))/7.; float l=dot(a.rgb,vec3(.3,.6,.1)), k=max(s*3.,.0012); if(l>k) a.rgb*=k/l; o=mix(b,a,uK); }`;
export const finalFrag = /* glsl */`
in vec2 vU; out vec4 o; uniform sampler2D tI,tB; uniform float uExp, uTime, uBloom, uFade; uniform vec3 uWB; uniform vec2 uPx;
vec3 curve(vec3 x){ vec3 a=x*x, b=a*a; return 15.5*b*a-40.14*b*x+31.96*b-6.868*a*x+.4298*a+.1191*x-.00232; }
vec3 agx(vec3 c){
  const mat3 toR=mat3(.6274,.0691,.0164,.3293,.9195,.0880,.0433,.0113,.8956), fromR=mat3(1.6605,-.1246,-.0182,-.5876,1.1329,-.1006,-.0728,-.0083,1.1187);
  const mat3 I=mat3(.856627153,.137318973,.111898213,.0951212405,.76124199,.0767994186,.0482516061,.101439036,.811302368), O=mat3(1.12710058,-.141329763,-.141329763,-.110606643,1.15782370,-.110606643,-.0164939387,-.0164939387,1.25193641);
  c=I*(toR*c); c=clamp((log2(max(c,1e-10))+12.47393)/16.5,0.,1.); c=curve(c);
  float l=dot(c,vec3(.2126,.7152,.0722)); c=pow(max(c*vec3(1.012,1.,.985),0.),vec3(1.12)); l=dot(c,vec3(.2126,.7152,.0722)); c=l+(c-l)*1.08;   // contrast + saturation look, slightly warm
  c=O*c; c=pow(max(c,0.),vec3(2.2)); return clamp(fromR*c,0.,1.);
}
void main(){
  vec3 c=texture(tI,vU).rgb; vec3 n=(texture(tI,vU+vec2(uPx.x,0.)).rgb+texture(tI,vU-vec2(uPx.x,0.)).rgb+texture(tI,vU+vec2(0.,uPx.y)).rgb+texture(tI,vU-vec2(0.,uPx.y)).rgb)*.25;
  vec3 sh=(c-n)/(1.+lum(n)*uExp); c=max(c+sh*.22,c*.6);                                   // gentle capture sharpening
  c=mix(c,texture(tB,vU).rgb,uBloom); vec2 q=vU-.5; q.x*=uPx.y/uPx.x; float v=dot(q,q); c*=mix(1.,.62,smoothstep(.10,1.05,v)); c=agx(c*uExp*uWB);
  vec3 s=mix(12.92*c,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)); float g=(hash(gl_FragCoord.xy+fract(uTime*7.13)*511.)+hash(gl_FragCoord.xy*1.3+fract(uTime*3.7)*311.)-1.); s+=g*.020*(1.-lum(s)*.7);
  o=vec4(s*uFade,1.);
}`;
