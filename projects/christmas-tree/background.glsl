#version 330
// 以設計座標計算夜空、樹冠下的冷色散光及樹頂的銀色光暈。
in vec2 uv;
out vec4 color;
float hash(vec2 p) {
    vec3 h=fract(p.xyx*.1031);
    h+=dot(h,h.yzx+33.33);
    return fract((h.x+h.y)*h.z);
}
float noise(vec2 p) {
    vec2 i=floor(p), f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
               mix(hash(i+vec2(0,1)),hash(i+vec2(1)),f.x),f.y);
}
void main(){
    vec2 p=uv*vec2(1600,900)-vec2(800,140);
    vec2 q=p/170.;
    float dust=0., gain=.55;
    for(int j=0;j<6;j++){
        dust+=gain*noise(q);
        q=mat2(1.7,1.1,-1.1,1.7)*q+7.;
        gain*=.5;
    }
    float tree=exp(-abs(p.x)/(95.+max(0.,p.y)*.43)-abs(p.y-350.)/490.);
    float halo=exp(-length(p)/86.);
    vec3 sky=vec3(.016,.024,.039)+vec3(.013,.023,.043)*dust
        +vec3(.018,.027,.048)*tree + vec3(.068,.085,.106)*halo;
    color=vec4(sky+vec3((hash(gl_FragCoord.xy)-.5)*.007),1.);
}