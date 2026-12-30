#version 330
// 黃金星雲。視野以主陣圓心為原點，一個座標單位為畫面高度。
in vec2 uv;
out vec4 frag;
uniform sampler2D field;
const mat2 turn = mat2(.8,.6,-.6,.8);
const vec3 brass = vec3(.93,.608,.215);
const vec3 sun = vec3(1.,.84,.45);
const vec3 silk = vec3(1.,.94,.76);
vec2 grad(ivec2 i) { return texelFetch(field,i & ivec2(255),0).rg; }
float gradientNoise(vec2 p) {
    ivec2 i=ivec2(floor(p));
    vec2 d=fract(p), t=d*d*d*(d*(d*6.-15.)+10.);
    float a=dot(grad(i),d);
    float b=dot(grad(i+ivec2(1,0)),d-vec2(1.,0.));
    float c=dot(grad(i+ivec2(0,1)),d-vec2(0.,1.));
    float e=dot(grad(i+ivec2(1)),d-1.);
    return 1.57*mix(mix(a,b,t.x),mix(c,e,t.x),t.y);
}
// 每層旋轉採樣方向，消除規則方格。decay 較大時會留下更多細紋。
float fb(vec2 p,int count,float decay) {
    float a=.62,v=0.;
    for(int i=0;i<count;++i) {
        v+=a*gradientNoise(p);
        p=turn*p*2.07+vec2(8.23,3.97);
        a*=decay;
    }
    return v;
}
float bell(float x) {return exp(-x*x);}
float hash(vec2 x){
    vec3 q=fract(x.xyx*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
// 亮星稀疏，星塵集中在雲帶的照明邊緣。強度在圓心內降低。
vec3 stars(vec2 p,float count,float size,float chance) {
    vec2 x=p*count;
    vec2 id=floor(x);
    float k=hash(id+2.);
    if(k>chance)return vec3(0.);
    vec2 pos=.17+.66*vec2(hash(id),hash(id-67.));
    vec2 d=(fract(x)-pos)/(count*size);
    float m=.33+.67*hash(id+17.);
    float r=dot(d,d)/(m*m);
    vec3 tint=mix(vec3(.71,.81,.92),silk,hash(id+26.));
    return tint*m*(1.68*exp(-r)+.19*exp(-.16*r)+.036*exp(-.024*r));
}
void main(){
    vec2 p=(uv-.5)*vec2(16./9.,1.);
    float r=length(p);
    // 將斜向星雲捲繞於同一圓心，讓兩股塵帶由左下往右上翻捲。
    vec2 q=mat2(.914,.406,-.406,.914)*p;
    q.y+=.055*sin(6.1*q.x+.38);
    vec2 g=vec2(fb(q*3.2+7.,6,.49),fb(q*3.2-16.,6,.51));
    vec2 w=q+.125*g;
    vec2 f=vec2(fb(w*6.2+2.3,7,.52),fb(w*5.7-52.,7,.50));
    vec2 b=w+.063*f;
    float mass=fb(b*vec2(5.5,10.1)+19.,8,.54);
    float cloud=fb(b*vec2(11.,24.)+3.,8,.55);
    float grain=fb(p*102.+4.*b+4.,5,.58);
    float ridge=length(b*vec2(.81,1.27))-.395;
    float flow=b.y-.065*sin(8.*b.x+1.)+.034*cloud;
    float arm=bell(flow/.18)*(.62+.46*smoothstep(.31,.74,abs(q.x)));
    float wreath=bell(ridge/.098);
    float m=arm+.73*wreath+.21*bell(flow/.4);
    float dust=.29+.66*mass+.42*cloud+.115*grain;
    float rim=exp(-abs(dust-.13)*8.);
    float v=.54*cloud+.33*mass+.13*grain;
    float filament=bell((v-.1)*10.)+.6*bell((v+.046)*18.);
    float dark=smoothstep(-.31,.16,dust);
    float light=m*(.065+.28*dark+.57*max(dust,0.)+.3*rim+.14*filament);
    float core=smoothstep(.176,.423,r);
    float mask=.09+.91*core;
    float wisps=exp(-abs(ridge+.028*cloud)*55.)+exp(-abs(flow-.026)*44.);
    float energy=mask*(light*.69+wisps*(.36+.32*mass))*(.75+.81*max(.0,f.x+.17));
    // 青黑宇宙、赭金陰影、琥珀散射、淡金發光邊，保留暗部層次。
    vec3 color=vec3(.018,.023,.033)+vec3(.018,.023,.035)*(.72+g.y+.28*cloud);
    color+=vec3(.13,.094,.041)*mask*m*(.68+.47*mass);
    color+=brass*(1.-exp(-.76*energy));
    color+=sun*.57*smoothstep(.54,1.62,energy);
    color+=silk*.29*smoothstep(.86,1.68,energy);
    color*=1.-.23*smoothstep(.64,1.06,r);
    color+=vec3(.045,.032,.014)*bell((r-.32)/.045);
    vec3 dustStars=stars(p+3.,203.,.00037,.43)*(.09+.65*m);
    dustStars+=stars(p-6.,76.,.00061,.28)*.43;
    dustStars+=stars(p+2.,23.,.00106,.11)*.92;
    // 在半周副陣背後收斂亮度，讓星雲邊緣的金線避開九條弦。
    float shelter=bell(length((uv-vec2(1350./1600.,176./900.))*vec2(1600.,900.))/130.);
    color*=1.-.76*shelter;
    // 亮端柔和壓縮，給發光塵帶的內側保留細節。
    vec3 shoulder=max(color-.49,vec3(0.));
    color=min(color,vec3(.49))+.63*(1.-exp(-shoulder/.63));
    color+=dustStars*(.16+.84*core);
    color+=(hash(floor(uv*vec2(3840.,2160.)))-.5)*(.008+.030*energy);
    frag=vec4(color,1.);
}
