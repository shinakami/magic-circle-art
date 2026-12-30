#version 330
// 金色雲脊沿環繞方向輕微流動，所有調制頻率取整數，滿一圈即閉合。
in vec2 uv;
out vec4 frag;
uniform sampler2D neb;
uniform float phase, flow_amount;
void main(){
    vec2 p=(uv-.5)*vec2(16./9.,1.);
    float d=length(p);
    float drift=phase+4.*d+1.3*p.x;
    vec2 tangent=vec2(-p.y,p.x);
    vec2 offset=.005*flow_amount*smoothstep(.22,.45,d)
                *(tangent*sin(drift)+.41*p*cos(drift*2.));
    vec3 base=texture(neb,clamp(uv+offset,.0,1.)).rgb;
    float glow=.14*cos(phase-8.*d+3.*p.y)+.045*sin(2.*phase+p.x*19.);
    float energy=flow_amount*smoothstep(.045,.49,base.r);
    frag=vec4(base*(1.+glow*energy*vec3(1.,.96,.8)),1.);
}