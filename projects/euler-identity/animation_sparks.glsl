#version 330
// 桌面 01 與 05 的座標均已換到 1600×900。正相位逆時針，螢幕 Y 向下。
in vec2 uv;
out vec4 frag;
uniform vec2 centers[32];
uniform float radii[32];
uniform float phase;
uniform int body_count;
const float TAU = 6.28318530718;
const float PI = TAU*.5;
const vec3 gold = vec3(.89,.71,.48);
const vec3 ice = vec3(.50,.75,.84);
const vec3 ivory = vec3(.92,.94,.89);
float px;
vec2 p;
vec3 light = vec3(0.);

float stroke(float d, float w) {
    return 1. - smoothstep(max(0., w*.5-px), w*.5+px, abs(d));
}
float line(vec2 a, vec2 b, float w) {
    vec2 ab = b-a;
    float t = clamp(dot(p-a,ab)/max(dot(ab,ab),1e-6), 0., 1.);
    return stroke(length(p-a-t*ab),w);
}
// 只有交點略帶暈光，外圈和刻度維持原本的細線。
void pin(vec2 q, vec3 c, float r) {
    vec2 v = (p-q)/r;
    float d = dot(v,v);
    light += c*(1.34*exp(-d)+.19*exp(-.17*d)+.053*exp(-.027*d));
}
// 兩個傾角不同的衛星，用同一個 z 顯示實軸投影和虛軸投影。
void projection(vec2 center, float radius, vec2 z, vec2 mask, vec3 c) {
    if (distance(p,center)>radius+16.) return;
    vec2 q = center+radius*z;
    vec2 axis = center+radius*z*mask;
    light += c*.8*line(axis,q,.90);
    pin(q,ivory,2.5);
    pin(axis,c,2.25);
}

void main() {
    vec2 size = vec2(1600.,900.);
    p = uv*size;
    px = max(.29,fwidth(p.x)*.66);
    float theta = mod(phase,TAU);
    float u = theta/TAU;
    vec2 z = vec2(cos(theta), sin(theta));
    vec2 radial = vec2(z.x,-z.y);
    vec2 center = centers[0]*size;
    float R = radii[0]*1600./960.;
    vec2 q = center + R * vec2(z.x, -z.y);
    vec2 d = p-center;
    float r = length(d);
    float t = mod(atan(-d.y,d.x)+TAU,TAU);
    float trail = mod(theta-t+TAU,TAU);
    float endFade = 1.-smoothstep(.91,1.,u);
    float halfTurn = exp(-pow(abs(u-.5)*25.,2.));

    if (r < 290.) {
        // 相位弧、單位向量和兩條虛線共用同一個圓上點 q。
        vec2 re = vec2(q.x,center.y), im = vec2(center.x,q.y);
        light += .84*gold*line(center,re,1.55);
        light += .84*ice*line(center,im,1.55);
        light += .85*gold*line(q,re,1.12)*step(4.,mod(abs(p.y-q.y),7.5));
        light += .85*ice*line(q,im,1.12)*step(4.,mod(abs(p.x-q.x),7.5));
        light += .93*ivory*line(center,q,1.33);
        vec2 back = q-radial*10.;
        vec2 normal = vec2(z.y,z.x)*3.25;
        light += ivory*(line(back+normal,q,1.12)+line(back-normal,q,1.12));
        light += gold*(.74*stroke(r-R,1.58)+stroke(r-50.,1.12))*step(t,theta)*endFade;
        light += gold*exp(-trail*4.)*(.12*exp(-abs(r-R)*.25)+stroke(r-R,1.62));
        pin(q,ivory,2.62);
        pin(re,gold,2.4);
        pin(im,ice,2.4);
        light += gold*.87*stroke(length(p-re)-6.1,.86);
        light += ice*.87*stroke(length(p-im)-6.1,.86);
        light += ivory*stroke(length(p-q)-6.1,.89);
        pin(center-vec2(R,0.),gold*halfTurn,3.8);
        light += .78*ivory*line(center+260.*radial,center+271.*radial,1.14);
        pin(center+268.75*radial,ivory,1.86);
    }
    // 左上四點按 1, i, -1, -i 亮起。
    vec2 wheel = centers[1]*size;
    if (length(p-wheel)<55.) {
        for (int j=0; j<4; j++){
            float a = TAU*.25*float(j);
            pin(wheel+38.*vec2(cos(a),-sin(a)),ivory*pow(max(0.,cos(theta-a)),12.),2.85);
        }
    }
    // 右上只推演到 π；負實軸在整段後半保持點亮。
    vec2 pole = centers[2]*size;
    if (distance(p,pole)<145.) {
        float a = min(theta, PI);
        float vis = smoothstep(.29,.35,u)*(1.-smoothstep(.91,1.,u));
        vec2 target = pole+109.*vec2(cos(a),-sin(a));
        pin(target,gold*vis,2.8+halfTurn*1.7);
        light += gold*.79*vis*line(pole,target,1.21);
        light += gold*.34*halfTurn*stroke(length(p-pole)-123.75,1.3);
    }
    // 右側螺線的中心前進一個節距，橢圓切面上的點同時轉一圈。
    if (p.x>990. && p.x<1520. && p.y>350. && p.y<650.) {
        vec2 axis = vec2(1066., 558.) + vec2(380., -110.) * u;
        vec2 h = axis + vec2(29.,-8.4)*z.x + vec2(-18.,-62.)*z.y;
        float vis = smoothstep(0.,.037,u)*(1.-smoothstep(.956,1.,u));
        pin(h,ivory*vis,2.94);
        light += ice*.76*vis*line(axis,h,1.06);
        vec2 v = p-axis;
        vec2 crossSection = vec2(dot(v,vec2(.9606,-.2785)),dot(v,vec2(-.2785,-.9606)));
        float sd = (length(crossSection/vec2(30.2,64.55))-1.)*40.;
        light += ice*.42*vis*stroke(sd,.82);
    }
    projection(vec2(188.,759.)*(25./24.),57.5,radial,vec2(1.,0.),gold);
    projection(vec2(1422.,637.)*(25./24.),82.5,radial,vec2(0.,1.),ice);
    // 其餘星點各以整數圈數完成一個循環。
    for (int j=3; j<min(body_count,32); j++){
        float a=theta*float(j-2)+float(j);
        pin(centers[j]*size+radii[j]*1600./960.*vec2(cos(a),sin(a)),ivory*.82,1.95);
    }
    frag=vec4(light,1.);
}
