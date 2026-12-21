// Instanced loops around a deforming spatial centreline. One draw, no assets.
const vertex = `#version 300 es
precision highp float;
uniform vec4 motion; // time, phase, azimuth, elevation
uniform vec4 frame;  // aspect, number of loops, level, segments per loop
out vec4 tint;
const float tau=6.2831853;
mat2 spin(float a) {return mat2(cos(a),sin(a),-sin(a),cos(a));}
void main() {
  float s=float(gl_InstanceID)/frame.y;
  float u=s*tau;
  float v=tau*float(gl_VertexID)/frame.w;
  float time=motion.x;
  float lock=smoothstep(0.,3.,motion.y);
  float amp=(1.-lock*.85)*(1.+frame.z*.85);
  float fold=sin(3.*u-time*.66);
  float wave=sin(2.*u+time*.45);
  float r=.615+amp*(.089*fold+.048*sin(5.*u+time*.53));
  float tube=.216+amp*(.083*wave+.042*cos(5.*u-time)+.016*cos(17.*u));
  tube*=1.+.07*sin(v*3.+u*6.-time);
  float ring=r+tube*cos(v);
  vec3 p=vec3(ring*cos(u),ring*sin(u),tube*1.20*sin(v)+amp*(.20*wave+.115*cos(3.*u+time*.48)));
  p.xy=spin(.19+time*.035)*p.xy;
  p.yz=spin(.72+motion.w+.09*cos(time*.38))*p.yz;
  p.xz=spin(motion.z)*p.xz;
  p.xy=spin(.54)*p.xy;
  // Gathering voices, proposals, review, closed commitments.
  float cut=smoothstep(.6,1.,motion.y)*(1.-smoothstep(2.,3.,motion.y));
  float sliceMask=step(.12,fract(6.*s));
  float z=p.z;
  vec2 xy=p.xy*(.979/(1.-.18*z))*vec2(min(1.,1./frame.x),min(1.,frame.x));
  gl_Position=vec4(xy,-z*.6,1.);
  float color=smoothstep(-.74,.65,p.x*.73+p.y*.48+.15*sin(u*3.+v));
  vec3 warm=mix(vec3(1.,.23,.085),vec3(1.,.67,.36),smoothstep(.15,.9,cos(v+u*2.-time*.3)));
  vec3 cool=mix(vec3(.26,.22,1.),vec3(.36,.79,1.),smoothstep(-.9,.9,sin(u*3.+v+time*.21)));
  vec3 ink=mix(warm,vec3(.84,.31,.72),smoothstep(.19,.55,color));
  ink=mix(ink,cool,smoothstep(.49,.82,color));
  ink=mix(ink,vec3(.12,.91,.66),lock*lock*.74);
  float rim=pow(abs(cos(v-.62*sin(u))),8.);
  float trail=pow(.5+.5*cos(u*3.-time*1.55),18.);
  float light=.52+.56*smoothstep(-.55,.58,z)+rim*.21+trail*.18;
  tint=vec4(ink*light+rim*.08,(.57+.25*rim+.13*trail)*mix(1.,sliceMask,cut));
}`
const fragment = `#version 300 es
precision highp float;
in vec4 tint;
out vec4 pixel;
void main(){pixel=tint;}`

export function buildSignal(canvas: HTMLCanvasElement) {
  const gl=canvas.getContext('webgl2',{ alpha:true, antialias:true, depth:false, powerPreference:'low-power' })
  if(!gl) return
  const program=gl.createProgram()!
  for(const [type,source] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]] as const){
    const shader=gl.createShader(type)!
    gl.shaderSource(shader,source)
    gl.compileShader(shader)
    gl.attachShader(program,shader)
    gl.deleteShader(shader)
  }
  gl.linkProgram(program)
  if(!gl.getProgramParameter(program,gl.LINK_STATUS)){gl.deleteProgram(program);return}
  gl.useProgram(program)
  gl.enable(gl.BLEND)
  gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA)
  const motion=gl.getUniformLocation(program,'motion')
  const frame=gl.getUniformLocation(program,'frame')
  return {
    draw(t:number, phase:number, x:number, y:number, level:number) {
      const size=Math.min(canvas.width,canvas.height)
      const loops=Math.max(120,Math.min(420, Math.floor(size*.53)))
      const segments=size>490?144:80
      gl.viewport(0,0,canvas.width,canvas.height)
      gl.clear(gl.COLOR_BUFFER_BIT)
      gl.uniform4f(motion,t,phase,x,y)
      gl.uniform4f(frame,canvas.width/canvas.height,loops,level,segments)
      gl.drawArraysInstanced(gl.LINE_LOOP,0,segments,loops)
    },
    dispose(){gl.deleteProgram(program)}
  }
}
