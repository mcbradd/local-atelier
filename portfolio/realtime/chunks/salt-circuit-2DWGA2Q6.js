import{a as ze}from"./chunk-SJRIURCV.js";import"./chunk-RJKK2RCV.js";import"./chunk-VC46IEJQ.js";function ue(e,t){let u=e.findIndex(x=>x[0]>=t);u<0&&(u=e.length-1);let i=e[Math.max(0,u-1)],c=e[u],n=Math.max(0,Math.min(1,(t-i[0])/(c[0]-i[0]||1)));return i.map((x,r)=>x+(c[r]-x)*n)}async function me(e,t){let u=await fetch(e);if(!u.ok)throw Error("Missing Salt station asset "+e);return u[t]()}async function we({THREE:e,renderer:t,assetURL:u},i){let c=M=>u("data/salt-circuit/station/"+i+"/"+M),[n,x,r]=await Promise.all([me(c("surface.json"),"json"),me(c("surface.bin"),"arrayBuffer"),me(c("motion.json"),"json")]),g=new e.Scene,m=new Set,l=[],a=new e.TextureLoader,s={head:new e.Group,suit:new e.Group,set:new e.Group};g.add(...Object.values(s));let d=new e.PerspectiveCamera(2*Math.atan(360/n.focal)*180/Math.PI,16/9,.01,2200);d.setViewOffset(1280,720,0,360-n.cy,1280,720);let o=new e.DirectionalLight(16777215,Math.PI*.46),h=new e.Vector3(0,1,0);g.add(new e.AmbientLight(16777215,Math.PI*.79),o,o.target);function z(...M){M.forEach(A=>m.add(A))}function v(M,A,C="set",P=!1){let p=[...M.name].reduce((F,D)=>(F*33+D.charCodeAt(0))%8191,17),b={final:A,clay:new e.MeshStandardMaterial({color:11184810,side:e.DoubleSide}),mesh:new e.MeshBasicMaterial({wireframe:!0,color:10602700}),ids:new e.MeshBasicMaterial({color:new e.Color().setHSL((p*.618+.15)%1,.76,.48),side:e.DoubleSide}),effects:P?A:new e.MeshBasicMaterial({color:1118228,side:e.DoubleSide})};return M.material=A,z(M.geometry,...Object.values(b)),s[C].add(M),l.push({mesh:M,mats:b}),M}let f=await Promise.allSettled(n.objects.map(async M=>{let A=new e.BufferGeometry;z(A),A.setAttribute("position",new e.BufferAttribute(new Float32Array(x,...M.pos),3)),A.setAttribute("uv",new e.BufferAttribute(new Uint16Array(x,...M.uv),2,!0)),A.setIndex(new e.BufferAttribute(new Uint32Array(x,...M.index),1)),A.computeVertexNormals();let C=M.map?await a.loadAsync(c(M.map)):null;C&&(C.flipY=!1,C.colorSpace=e.SRGBColorSpace,C.anisotropy=4,z(C));let P=new e.MeshPhysicalMaterial({map:C,color:C?16777215:new e.Color(...M.color.map(b=>b/255)).convertSRGBToLinear(),envMapIntensity:.025,roughness:M.name.includes("shell")?.54:.9,metalness:0,specularIntensity:.015,side:e.DoubleSide}),p=new e.Mesh(A,P);p.name=M.name,v(p,P,M.group)}));function y(){m.forEach(M=>M.dispose())}let k=f.find(M=>M.status==="rejected");if(k)throw y(),k.reason;let w=i==="pilot"?new e.Vector3(.236,1.617,-.925):new e.Vector3(-4.9,.73,-24);function S({frame:M,light:A=0,pass:C="final"}){let P=ue(r.cameras,M);d.position.fromArray(P,1),d.quaternion.fromArray(P,4).normalize(),o.position.set(-.64,.72,.32).applyAxisAngle(h,A);for(let{mesh:p,mats:b}of l)p.material=b[C]||b.final}return{T:e,renderer:t,scene:g,camera:d,orbitTarget:w,groups:s,surface:n,motion:r,register:v,retain:z,dispose:y,update:S,url:c}}function ye(e,t=!1){let{T:u,scene:i,motion:c,surface:n,retain:x}=e,r=c.atmosphere,g=r.map(([,a])=>new u.Color(...a.map(s=>s/255)).convertSRGBToLinear()),m=new u.ShaderMaterial({side:u.BackSide,depthWrite:!1,uniforms:{stops:{value:r.map(a=>a[0])},colors:{value:g},sunTurn:{value:0}},vertexShader:`
    varying vec3 positionW;
    void main(){positionW=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(positionW,1.);}
  `,fragmentShader:`
    varying vec3 positionW;uniform float stops[${r.length}],sunTurn;uniform vec3 colors[${r.length}];
    void main(){
      vec3 ray=normalize(positionW-cameraPosition);
      float elevation=ray.y/max(.18,length(ray.xz));
      float row=${n.cy.toFixed(1)}-elevation*${n.focal.toFixed(1)};
      vec3 c=colors[0];
      for(int i=1;i<${r.length};i++)c=mix(c,colors[i],clamp((row-stops[i-1])/(stops[i]-stops[i-1]),0.,1.));
      c*=${t?"1.":".900"}+${t?"0.022":"0.095"}*cos(atan(ray.z,ray.x)-sunTurn+2.88);
      gl_FragColor=vec4(c,1.);
      #include <colorspace_fragment>
    }
  `}),l=new u.Mesh(new u.SphereGeometry(1550,60,32),m);return l.renderOrder=-100,i.add(l),x(l.geometry,m),({light:a,pass:s})=>{m.uniforms.sunTurn.value=a||0,l.visible=s==="final"}}function De(e){let{T:t,register:u,motion:i}=e,c=new t.Group,n=new t.MeshStandardMaterial({color:4532005,roughness:.9}),x=new t.MeshStandardMaterial({color:15678997,roughness:.88}),r=new t.MeshStandardMaterial({color:4990238,roughness:.72}),g=(f,y,k)=>{let w=new t.Mesh(y,k);return w.name=f,u(w,k),c.add(w),w},m=(f,y,k,w,S,M)=>{let A=g(f,new t.SphereGeometry(1,20,16),M);return A.position.fromArray(y),A.scale.set(k,w,S),A},l=m("red-suit",[0,1.12,0],.19,.355,.126,x),a=m("belt",[0,.87,0],.167,.13,.12,x),s=m("head",[0,1.576,-.006],.093,.123,.097,n),d=m("hair",[0,1.631,.002],.097,.076,.098,r);function o(f,y,k,w,S){let M=g(f,new t.CylinderGeometry(w,k,y,12,3),S),A=new t.Vector3(0,1,0),C=new t.Vector3;return(P,p)=>{C.subVectors(p,P),M.position.copy(P).lerp(p,.5),M.scale.y=C.length()/y,M.quaternion.setFromUnitVectors(A,C.normalize())}}let h=(f,y,k)=>new t.Vector3(f,y,k),z=[-1,1].map(f=>({side:f,upper:o("thigh",.43,.066,.085,x),lower:o("shin",.41,.041,.059,x),foot:m("boot",[0,0,0],.054,.038,.097,r)})),v=[-1,1].map(f=>({side:f,upper:o("upper-arm",.27,.047,.063,x),lower:o("forearm",.24,.036,.051,x),hand:m("glove",[0,0,0],.042,.064,.042,n)}));return e.scene.add(c),f=>{let[,y,k,w,S,M,A,C]=ue(i.walker,f),P=2060/(w-e.surface.cy);c.position.set((y-640)*P/1030,.012,-P);let p=(w-k)/1030*P/1.7;c.scale.setScalar(p);let b=(f-16)*.128;for(let{side:F,upper:D,lower:V,foot:I}of z){let G=Math.sin(b)*F,j=h(((F===-1?S:M)-y)*P/1030/p,.054+.025*Math.max(0,G),.13*G),B=h(F*.095,.43+.035*G,j.z*.36-.059);D(h(F*.092,.86,0),B),V(B,j),I.position.copy(j),I.position.z-=.03}for(let{side:F,upper:D,lower:V,hand:I}of v){let G=-Math.sin(b)*F,j=h(((F===-1?A:C)-y)*P/1030/p,.72+.018*G,.092*G),B=h(F*.212,.996,.048*G);D(h(F*.145,1.36,0),B),V(B,j),I.position.copy(j)}l.rotation.y=.12*Math.sin(b),a.rotation.y=-l.rotation.y*.6,s.rotation.y=d.rotation.y=.13}}function ke(e){let{T:t,scene:u,retain:i}=e,c=[[410,461,79,46,40,.3],[426,418,76,29,23,.25],[458,401,77,24,22,.2],[465,461,73,49,32,.24],[661,412,75,41,50,.19],[697,459,67,60,32,.34],[838,467,63,56,49,.4],[867,472,62,80,46,.47],[920,492,61,90,59,.62],[975,501,55,91,58,.59],[1016,461,58,95,45,.46],[1054,396,68,69,57,.36],[1083,367,70,47,39,.24],[1122,400,72,49,39,.37],[1194,371,76,45,56,.27],[1216,332,79,42,36,.18],[1251,348,81,45,54,.24]],n=[];for(let[x,[r,g,m,l,a,s]]of c.entries()){let d=new t.ShaderMaterial({transparent:!0,depthWrite:!1,side:t.FrontSide,uniforms:{clock:{value:0},seed:{value:x*1.871},strength:{value:s},lamp:{value:0},mode:{value:0}},vertexShader:`varying vec3 p;varying vec3 eye;
        void main(){p=position;eye=(inverse(modelMatrix)*vec4(cameraPosition,1.)).xyz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,fragmentShader:`varying vec3 p;varying vec3 eye;uniform float clock,seed,strength,lamp,mode;
        float hash(vec3 p){p=fract(p*.3183099+vec3(.12,.61,.84));p*=19.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
        float noise3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z);}
        void main(){vec3 ray=normalize(p-eye);float path=max(0.,-2.*dot(p,ray));float a=0.;
          for(int j=0;j<10;j++){vec3 q=p+(float(j)+.5)*.1*path*ray;
            float r=length(q);vec3 s=q*2.+vec3(seed-clock*.048,clock*.06,0.);
            s.x+=.51*sin(s.y*2.4+seed);s.y+=.36*cos(s.z*2.+seed);
            float h=noise3(s)*.7+.3*noise3(s*2.7);
            a+=smoothstep(.34,.69,h)*(1.-smoothstep(.42,1.,r))*.16*path;}
          vec3 c=vec3(.85,.58,.305)*(.97+.07*cos(lamp+seed));if(mode==1.)c=vec3(.6);
          if(mode==3.)c=vec3(.79,.19,.04);
          gl_FragColor=vec4(c,clamp(a*strength*2.9,0.,.79));
          #include <colorspace_fragment>
        }`}),o=new t.Mesh(new t.SphereGeometry(1,22,16),d);o.position.set((r-640)*m/1030,2-(g-e.surface.cy)*m/1030,-m),o.scale.set(l*m/1030,a*m/1030,l*m/1030*.78),u.add(o),i(o.geometry,d),n.push(o)}return x=>{for(let r of n){r.visible=x.pass!=="mesh";let{uniforms:g}=r.material;g.clock.value=x.time,g.lamp.value=x.light,g.mode.value=["final","clay","mesh","ids","effects"].indexOf(x.pass)}}}function Fe(e){let{T:t,scene:u,retain:i,motion:c}=e,n=c.atmosphere.filter(v=>v[0]>=505),x=n.map(([,v])=>new t.Color(...v.map(f=>f/255)).convertSRGBToLinear()),r=new t.ShaderMaterial({side:t.DoubleSide,uniforms:{bands:{value:n.map(v=>v[0])},colors:{value:x},turn:{value:0},mode:{value:0}},vertexShader:"varying vec3 p;void main(){p=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}",fragmentShader:`varying vec3 p;uniform float bands[${n.length}],turn,mode;uniform vec3 colors[${n.length}];
    void main(){
      float row=514.5+2257./max(.7,length(p.xz));vec3 c=colors[0];
      for(int i=1;i<${n.length};i++)c=mix(c,colors[i],smoothstep(bands[i-1],bands[i],row));
      float lines=sin(p.z*1.3+sin(p.x*.21)+.4*sin(p.z*.17));
      float variation=.021*sin(p.x*.119+p.z*.137)+.012*lines+.013*sin(p.z*.56+p.x*.16);
      c*=1.+variation+smoothstep(-9.,5.,p.x)*.024+.025*cos(turn+.5);
      if(mode==1.)c=vec3(.24);if(mode==2.)c=vec3(.07);if(mode==3.)c=vec3(.28,.20,.035);if(mode==4.)c=vec3(.02);
      gl_FragColor=vec4(c,1.);
      #include <colorspace_fragment>
    }`}),g=new t.PlaneGeometry(3200,3200);g.rotateX(-Math.PI/2);let m=g.getAttribute("position");for(let v=0;v<m.count;v++)m.setY(v,-.52+.143*m.getZ(v));let l=new t.Mesh(g,r);u.add(l),i(g,r);let a=256,s=128,d=new Uint8Array(a*s*4);for(let v=0;v<s;v++)for(let f=0;f<a;f++){let y=(f/a-.5)*Math.PI*2,k=Math.sin((v/s-.5)*Math.PI),w=k>0?[.32-.18*k,.49-.12*k,.51-.07*k]:[.43,.35,.265],S=Math.exp(-((y+1.18)**2/.2+(k-.57)**2/.095)),M=4*(v*a+f);for(let A=0;A<3;A++)d[M+A]=Math.min(255,255*(w[A]+S*.5));d[M+3]=255}let o=new t.DataTexture(d,a,s);o.mapping=t.EquirectangularReflectionMapping,o.colorSpace=t.SRGBColorSpace,o.needsUpdate=!0;let h=new t.PMREMGenerator(e.renderer),z=h.fromEquirectangular(o);h.dispose(),o.dispose(),i(z),u.environment=z.texture;for(let v of["enamel-pressure-shell","near-ear-service-cover","far-ear-service-cover","near-pressure-connector","far-pressure-connector"]){let f=e.groups.head.getObjectByName(v);if(!f)continue;let y=f.material;y.metalness=v.includes("shell")?.065:.33,y.roughness=v.includes("shell")?.38:.49,y.specularIntensity=.42,y.clearcoat=v.includes("shell")?.125:.06,y.clearcoatRoughness=.46,y.envMapIntensity=.24,y.needsUpdate=!0}return v=>{u.environmentRotation.y=v.light,r.uniforms.turn.value=v.light,r.uniforms.mode.value=["final","clay","mesh","ids","effects"].indexOf(v.pass)}}function Pe(e){let{T:t,scene:u,retain:i}=e,c=9,n=256,x=[],r=[],g=[];for(let f=0;f<c;f++)for(let y=0;y<=n;y++){let k=2*Math.PI*y/n,w=f/(c-1),S=193+w*270,M=.55+.25*Math.sin(k*5+.7)+.15*Math.sin(k*13)+.05*Math.sin(37*k),A=-.3+Math.sin(Math.PI*w)*M*3.2;x.push(Math.sin(k)*S,A,Math.cos(k)*S);let C=new t.Color().setRGB((197+14*M)/255,(163+8*M)/255,(122+15*w)/255,t.SRGBColorSpace);if(r.push(C.r,C.g,C.b),f+1<c&&y<n){let P=f*(n+1)+y;g.push(P,P+n+1,P+1,P+1,P+n+1,P+n+2)}}let m=new t.BufferGeometry;m.setIndex(g),m.setAttribute("position",new t.Float32BufferAttribute(x,3)),m.setAttribute("color",new t.Float32BufferAttribute(r,3)),m.computeVertexNormals();let l=new t.MeshStandardMaterial({vertexColors:!0,roughness:1,side:t.DoubleSide}),a=new t.Mesh(m,l);a.name="distant-salt-ridges",e.register(a,l);let s=new t.IcosahedronGeometry(1,0),d=new t.MeshStandardMaterial({color:15657684,roughness:.96}),o=160,h=new t.InstancedMesh(s,d,o),z=new t.Object3D,v=f=>{let y=Math.sin(f*73.87+15.23)*16237.57;return y-Math.floor(y)};for(let f=0;f<o;f++){let y=(v(f+13)-.38)*51,k=-16-v(f+23)*9,w=640+y/-k*1030,S=e.surface.cy+2060/-k,M=552+Math.max(0,w-175)*.102,C=S<M&&S>M-8?.015+.056*v(f+41):0;z.position.set(y,.013,k),z.scale.set(C*1.6,C*.7,C),z.rotation.y=v(f+82)*6.28,z.updateMatrix(),h.setMatrixAt(f,z.matrix)}u.add(h),i(s,d,h)}function Ve(e){let{T:t,scene:u,retain:i}=e,c=new t.PlaneGeometry(670,670),n={uniforms:{...ze.ReflectorShader.uniforms,clock:{value:0},mode:{value:0}},vertexShader:`uniform mat4 textureMatrix;varying vec4 reflection;varying vec3 p;
      void main(){reflection=textureMatrix*vec4(position,1.);p=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,fragmentShader:`uniform sampler2D tDiffuse;uniform float clock,mode;varying vec4 reflection;varying vec3 p;
      void main(){vec2 uv=reflection.xy/reflection.w;
        float wave=sin(p.z*.84+p.x*.15+clock*.7)*sin(p.x*.65+clock*.45);
        vec3 reflected=texture2D(tDiffuse,uv+vec2(wave*.00024,0.)).rgb;
        vec3 c=mix(vec3(.29,.405,.327),reflected,.81);
        if(mode==1.)c=vec3(.42); if(mode==2.)c=vec3(.11,.16,.19);
        if(mode==3.)c=vec3(.015,.28,.52); if(mode==4.)c=reflected;
        gl_FragColor=vec4(c,1.);
        #include <colorspace_fragment>
      }`},x=new ze(c,{textureWidth:1024,textureHeight:576,multisample:0,clipBias:15e-5,shader:n});return x.rotation.x=-Math.PI/2,u.add(x),i(x,c),r=>{x.material.uniforms.clock.value=r.time,x.material.uniforms.mode.value=["final","clay","mesh","ids","effects"].indexOf(r.pass)}}async function Ce(e){let t=await we(e,"flats");Pe(t);let u=De(t),i=Ve(t),c=ke(t),n=ye(t),{scene:x,camera:r,orbitTarget:g,renderer:m}=t,l=new t.T.Vector3;return{scene:x,camera:r,orbitTarget:g,update(a){t.update(a),u(a.frame),i(a),c(a),n(a)},render(){if(r.position.y<.22){l.copy(r.position).sub(g);let a=l.length();l.y=0,l.setLength(Math.sqrt(Math.max(0,a*a-(.22-g.y)**2))),r.position.copy(g).add(l),r.position.y=.22,r.lookAt(g)}m.render(x,r)},dispose:t.dispose}}function Ke(e,t){let{T:u,groups:i,retain:c}=e,n=new u.BufferGeometry;n.setAttribute("position",new u.Float32BufferAttribute(t.glass.flat(),3)),n.setIndex(t.tri),n.computeVertexNormals();let x=new u.ShaderMaterial({transparent:!0,depthWrite:!1,side:u.DoubleSide,uniforms:{lightDir:{value:new u.Vector3},mode:{value:0}},vertexShader:"varying vec3 p;varying vec3 n;void main(){p=(modelMatrix*vec4(position,1.)).xyz;n=mat3(modelMatrix)*normal;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}",fragmentShader:`varying vec3 p;varying vec3 n;uniform vec3 lightDir;uniform float mode;
    void main(){
      vec3 v=normalize(cameraPosition-p),N=normalize(n);if(dot(N,v)<0.)N=-N;
      vec3 reflected=reflect(-v,N);
      float f=.025+.52*pow(1.-abs(dot(v,N)),3.);
      vec3 env=mix(vec3(.285,.215,.155),vec3(.26,.43,.48),smoothstep(-.17,.17,reflected.y));
      float glint=pow(max(0.,dot(reflected,lightDir)),240.);
      float broad=pow(max(0.,dot(reflected,lightDir)),35.);
      vec3 c=env+glint*1.04+vec3(.82,.72,.48)*broad*.16;
      if(mode==3.)c=vec3(.02,.45,.73);
      gl_FragColor=vec4(c,clamp(f+glint*.66+broad*.10,.018,.68));
      #include <colorspace_fragment>
    }`}),r=new u.Mesh(n,x);return r.name="curved-pressure-visor",r.renderOrder=10,i.head.add(r),c(x,n),g=>{let m=x.uniforms;r.visible=g.pass!=="mesh",m.mode.value=["final","clay","mesh","ids","effects"].indexOf(g.pass),m.lightDir.value.set(-.53,.7,.48).normalize().applyAxisAngle(new u.Vector3(0,1,0),g.light)}}async function Qe(e,t){let{T:u}=e,i=[];for(let n of t.eyes){let x=A=>new u.Vector3(...n[A]),r=x("left"),g=x("right"),m=x("top"),l=x("lower"),a=g.clone().sub(r).normalize(),s=m.clone().sub(l).normalize(),d=a.clone().cross(s).normalize();d.z<0&&d.negate(),s.crossVectors(d,a).normalize();let o=g.distanceTo(r)*.5,h=m.distanceTo(l)*.5,v=m.clone().lerp(l,.5).clone().addScaledVector(d,-o*.925),f=new u.Group;f.position.copy(v),f.quaternion.setFromRotationMatrix(new u.Matrix4().makeBasis(a,s,d)),e.groups.head.add(f);let y=new u.Mesh(new u.SphereGeometry(o,48,36),new u.MeshPhysicalMaterial({roughness:.27,specularIntensity:.18}));y.name=n.name+"-cornea";let k=y.material;k.onBeforeCompile=A=>{A.vertexShader=`varying vec3 ocularNormal;
`+A.vertexShader.replace("#include <beginnormal_vertex>",`#include <beginnormal_vertex>
ocularNormal=normalize(position);`),A.fragmentShader=`varying vec3 ocularNormal;
`+A.fragmentShader.replace("#include <color_fragment>",`
        #include <color_fragment>
        vec3 eye=normalize(ocularNormal);
        float r=distance(eye,normalize(vec3(-.06,.06,1.)));
        float a=atan(eye.y,eye.x+.16);
        float fiber=.5+.5*sin(47.*a+8.*sin(13.*a)+18.*r);
        vec3 iris=mix(vec3(.047,.028,.018),vec3(.104,.085,.055),fiber*.62);
        iris=mix(vec3(.018,.015,.012),iris,1.-smoothstep(.47,.61,r));
        iris=mix(vec3(.009,.008,.006),iris,smoothstep(.24,.29,r));
        diffuseColor.rgb=mix(iris,vec3(.23,.18,.145),smoothstep(.59,.63,r));
        diffuseColor.rgb+=vec3(.70,.65,.56)*(1.-smoothstep(.018,.057,distance(eye,normalize(vec3(-.19,.22,1.)))));
      `)},e.register(y,k,"head"),f.add(y);let w=45,S=8;async function M(A){let C=new Float32Array(w*S*3),P=new Float32Array(w*S*2),p=[],b=new u.BufferGeometry,F=new u.BufferAttribute(C,3);for(let G=0;G<S-1;G++)for(let j=0;j<w-1;j++){let B=G*w+j;p.push(B,B+w,B+1,B+1,B+w,B+w+1)}for(let G=0;G<S;G++)for(let j=0;j<w;j++)P.set([j/(w-1),G/(S-1)],(G*w+j)*2);b.setIndex(p),b.setAttribute("position",F),b.setAttribute("uv",new u.BufferAttribute(P,2));let D=await new u.TextureLoader().loadAsync(e.url(n.name+(A?"-upper-lid.webp":"-lower-lid.webp")));D.flipY=!1,D.colorSpace=u.SRGBColorSpace,e.retain(D);let V=new u.MeshStandardMaterial({map:D,roughness:.87,side:u.DoubleSide,envMapIntensity:.02}),I=new u.Mesh(b,V);return I.name=n.name+(A?"-upper-lid":"-lower-lid"),e.register(I,V,"head"),f.add(I),G=>{for(let j=0;j<w;j++){let B=j/(w-1)*2-1,L=Math.sqrt(Math.max(0,1-B*B)),q=(A?h*(.72-1.64*G):-h*.82)*L;for(let J=0;J<S;J++){let Y=J/(S-1),W=B*o*.971,O=q*(1-Y)+(A?1:-1)*o*.91*L*Y,Z=Math.sqrt(Math.max(6e-7,o*o-W*W-O*O))+42e-5;F.setXYZ(J*w+j,W,O,Z)}}F.needsUpdate=!0,b.computeVertexNormals(),b.computeBoundingSphere()}}i.push(...await Promise.all([M(!0),M(!1)]))}let c=[[66,0],[107,.04],[119,.66],[121,.91],[125,.95],[127,.88],[131,.77],[137,.63]];return n=>{let x=ue(c,n)[1];for(let r of i)r(x)}}async function je(e){let t=await we(e,"pilot"),u,i;try{let m=await me(t.url("optics.json"),"json");u=Ke(t,m),i=await Qe(t,m)}catch(m){throw t.dispose(),m}let c=ye(t,!0),n=Fe(t),{scene:x,camera:r,orbitTarget:g}=t;return{scene:x,camera:r,orbitTarget:g,update(m){t.update(m);let l=ue(t.motion.garment,m.frame);t.groups.suit.position.fromArray(l,1),t.groups.suit.quaternion.fromArray(l,4).normalize(),c(m),n(m),u(m),i(m.frame)},dispose:t.dispose}}var be=[[-1.6,2.8,1.2],[1.1,1.65,-.8],[.6,.4,1.6]];function Be(e,t,u){let i=new e.Scene,c=new e.MeshBasicMaterial({side:e.DoubleSide});i.add(new e.Mesh(u,c));let n=be.map(()=>new e.PerspectiveCamera(70,1,.1,10)),x=be.map(()=>new e.WebGLRenderTarget(512,512,{depthTexture:new e.DepthTexture(512,512)})),r=be.map(()=>new e.Matrix4),g=new e.Vector3(0,1,0),m;return{uniforms:{depth0:{value:x[0].depthTexture},depth1:{value:x[1].depthTexture},depth2:{value:x[2].depthTexture},lightMatrix:{value:r}},update(l){if(!l||l===m)return;let a=t.getRenderTarget();for(let[s,d]of n.entries())d.position.fromArray(be[s]).applyAxisAngle(g,l),d.lookAt(0,0,0),d.updateMatrixWorld(),r[s].multiplyMatrices(d.projectionMatrix,d.matrixWorldInverse),t.setRenderTarget(x[s]),t.render(i,d);t.setRenderTarget(a),m=l},dispose(){c.dispose();for(let l of x)l.dispose()}}}async function Je(e,t,u){let c=new DataView(t).getUint32(12,!0),n=JSON.parse(new TextDecoder().decode(new Uint8Array(t,20,c))),x=a=>{let{byteOffset:s,byteLength:d}=n.bufferViews[a];return new Uint8Array(t,c+28+s,d)},r=n.meshes[0].primitives[0],g=(a,s,d)=>{let o=x(n.accessors[a].bufferView);return new e.BufferAttribute(new s(t,o.byteOffset,o.byteLength/s.BYTES_PER_ELEMENT),d)},m=new e.BufferGeometry;m.setAttribute("position",g(r.attributes.POSITION,Float32Array,3)),m.setAttribute("uv",g(r.attributes.TEXCOORD_0,Float32Array,2)),m.setAttribute("visibility",new e.BufferAttribute(u,4,!0)),m.setIndex(g(r.indices,Uint32Array,1)),m.computeVertexNormals(),m.computeBoundingBox();let l=await Promise.all(n.images.map(async a=>{let s=new Blob([x(a.bufferView)],{type:a.mimeType}),d=new e.Texture(await createImageBitmap(s,{colorSpaceConversion:"none"}));return d.generateMipmaps=!0,d.minFilter=e.LinearMipmapLinearFilter,d.flipY=!1,d.needsUpdate=!0,d}));return l[0].colorSpace=e.SRGBColorSpace,{mesh:m,maps:l}}var He=`
attribute vec4 visibility;
varying vec4 exposure;
varying vec3 world, smoothNormal;
varying vec2 tex;
void main(){
  world = (modelMatrix * vec4(position, 1.)).xyz;
  smoothNormal = normal;
  tex = uv;
  exposure = visibility;
  gl_Position = projectionMatrix * viewMatrix * vec4(world, 1.);
}`,Ee=`
uniform sampler2D paint, finish, shadow;
uniform highp sampler3D display;
uniform float turn;
uniform sampler2D depth0, depth1, depth2;
uniform mat4 lightMatrix[3];
uniform int stage, mode;
varying vec3 world, smoothNormal;
varying vec4 exposure;
varying vec2 tex;

// Sample a widening disk in light space. The depth field uses 0.1 to 10 m.
float visibilityAt(sampler2D depthMap, mat4 transform, vec3 normal, float radius) {
  vec4 clip=transform*vec4(world+.003*normal,1.);
  vec3 uvz=clip.xyz/clip.w*.5+.5;
  if(clip.w<=0. || any(greaterThan(abs(uvz.xy-.5),vec2(.49)))) return 1.;
  float receiver=clip.w;
  float distance=0.;
  float blocked=0.;
  for(int i=0;i<12;i++){
    float a=float(i)*2.4;
    vec2 offset=vec2(cos(a),sin(a))*sqrt((float(i)+.5)/12.)*.035;
    float sampleDepth=1./(10.-9.9*texture2D(depthMap,uvz.xy+offset).r);
    if(sampleDepth<receiver-.008){
      distance+=receiver-sampleDepth;
      blocked+=1.;
    }
  }
  float width=clamp(.71*radius*distance/(max(1.,blocked)*receiver*receiver),.002,.1);
  float visible=0.;
  for(int i=0;i<32;i++){
    float a=float(i)*2.4;
    vec2 offset=vec2(cos(a),sin(a))*sqrt((float(i)+.5)/32.)*width;
    float sampleDepth=1./(10.-9.9*texture2D(depthMap,uvz.xy+offset).r);
    visible+=step(receiver-.008,sampleDepth);
  }
  return visible/32.;
}

vec3 disk(vec3 center, float radius, float power, vec3 tint, vec3 N, vec3 V,
          vec3 diffuse, vec3 f0, float rough, float visibility) {
  vec3 offset = center - world;
  float dist = length(offset);
  vec3 L = offset / dist;
  float facing = max(dot(normalize(center), L), 0.);
  float lambert = max(dot(N,L),0.);
  float width = radius / dist;
  float soft = max(0., (dot(N,L) + width*.5) / (1.+width*.5));
  vec3 H = normalize(L+V);
  float nh = max(dot(N,H),0.);
  float nv = max(.05,dot(N,V));
  float a = rough*rough;
  float spread = a*a + width*width*.25;
  float d = 1. - nh*nh*(1.-spread);
  float specular = spread / (4.*d*d*max(.2,nv)) * lambert;
  vec3 reflected = reflect(-V,N);
  float edge = length(reflected-L);
  float penumbra = max(.13,a*1.65);
  float highlight = 1.-smoothstep(width-penumbra,width+penumbra,edge);
  specular = mix(specular,highlight/(width*width+penumbra*penumbra),.6);
  vec3 fresnel = f0 + (1.-f0)*pow(1.-max(0.,dot(V,H)),5.);
  return visibility*tint*power*facing/(39.4784*dist*dist) * (diffuse*soft + fresnel*specular*1.65);
}

void main(){
  vec3 V = normalize(cameraPosition-world);
  vec3 N = stage == 1 ? vec3(0,1,0) : normalize(cross(dFdx(world),dFdy(world)));
  if(dot(N,V)<0.) N = -N;
  if(stage==0 && dot(N,smoothNormal)>.7) N=normalize(mix(N,normalize(smoothNormal),.55));
  vec3 base = stage == 1 ? vec3(.8) : texture2D(paint,tex).rgb;
  vec2 rm = stage == 1 ? vec2(.5,0.) : texture2D(finish,tex).gb;
  if(mode==1) {base=vec3(.48); rm=vec2(.7,0.);}
  vec3 diffuse = base*(1.-rm.y);
  vec3 f0 = mix(vec3(.04),base,rm.y);
  vec4 visible = stage == 1 ? texture2D(shadow,vec2(world.x,-world.z)/1.7+.5) : exposure;
  if(turn!=0.){
    visible.xyz=vec3(visibilityAt(depth0,lightMatrix[0],N,1.),
                     visibilityAt(depth1,lightMatrix[1],N,.625),
                     visibilityAt(depth2,lightMatrix[2],N,.6));
  }
  mat3 r = mat3(cos(turn),0.,-sin(turn), 0.,1.,0., sin(turn),0.,cos(turn));
  vec3 sky = vec3(.32,.34,.37);
  vec3 bounce = mix(vec3(.79,.83,.88),sky,N.y*.5+.5);
  vec3 light = (diffuse+f0)*bounce*(.04+.64*visible.w);
  if(stage==1) light = diffuse*sky*(.09+.55*visible.w)*(1.-smoothstep(2.,7.,length(world)));
  else {
    vec3 mirror=reflect(-V,N);
    float ground=1.-smoothstep(-.55,.08,mirror.y);
    light+=f0*ground*visible.w*vec3(.52,.59,.67);
  }
  light += disk(r*vec3(-1.6,2.8,1.2),1.,175.,vec3(1,.87,.72),N,V,diffuse,f0,rm.x,visible.x);
  light += disk(r*vec3(1.1,1.65,-.8),.625,180.,vec3(.6,.82,1),N,V,diffuse,f0,rm.x,visible.y);
  light += disk(r*vec3(.6,.4,1.6),.6,27.,vec3(1,.67,.46),N,V,diffuse,f0,rm.x,visible.z);
  light *= stage==1 ? 2.75 : 2.1;
  if(stage==1) {
    light -= diffuse*sky*1.75*(.09+.55*visible.w)*(1.-smoothstep(2.,7.,length(world)));
    light *= mix(vec3(1.17,.95,.82),vec3(1.),smoothstep(.52,.98,visible.w));
  } else {
    light *= vec3(1.03,.97,.94);
    float edge=1.-max(dot(N,V),0.);
    light+=vec3(.65,.72,.85)*pow(edge,3.)*(.02+.58*visible.w)*(.3+.35*rm.x);
    light *= mix(.36,1.,smoothstep(.03,.6,visible.w));
  }
  vec3 coord = (clamp((log2(max(light,vec3(.00024414)))+12.)/16.,0.,1.)*47.+.5)/48.;
  vec3 color = texture(display,coord).rgb;
  if(mode==2) color=stage==1?vec3(.17):vec3(.83);
  if(mode==3) color=stage==1?vec3(.19,.21,.32):base.r>base.g*1.5?vec3(.95,.28,.1):vec3(.2,.72,.76);
  if(mode==4) color=stage==1?vec3(1.-visible.w,1.-visible.x,1.-visible.y):vec3(.05);
  gl_FragColor=vec4(color,1.);
}`;async function Ge({THREE:e,renderer:t,assetURL:u}){let i=async w=>{let S=await fetch(u(w));if(!S.ok)throw Error("Missing studio asset "+w);return S.arrayBuffer()},c="data/salt-circuit/sim/",[n,x,r,g]=await Promise.all([i("../salt-circuit/media/pixal.glb"),i(c+"housing.bin"),i(c+"floor.bin"),i(c+"display.bin")]),{mesh:m,maps:l}=await Je(e,n,new Uint8Array(x)),a=new e.DataTexture(new Uint8Array(r),256,256),s=new Uint8Array(g),d=new Uint8Array(s.length*4/3);for(let w=0;w<s.length;w+=3)d.set(s.subarray(w,w+3),w*4/3);let o=new e.Data3DTexture(d,48,48,48);for(let w of[a,o])w.minFilter=w.magFilter=e.LinearFilter,w.needsUpdate=!0;let h=new e.Scene,z=new e.PerspectiveCamera(1,16/9,.01,250);z.filmGauge=36,z.setFocalLength(59);let v=new e.Vector3(0,-.025,0),f=new e.PlaneGeometry(200,200);f.rotateX(-Math.PI/2),f.translate(0,m.boundingBox.min.y-5e-4,0);let y=Be(e,t,m),k=[m,f].map((w,S)=>{let M={...y.uniforms,paint:{value:l[0]},finish:{value:l[1]},shadow:{value:a},display:{value:o},stage:{value:S},mode:{value:0},turn:{value:0}},A=new e.ShaderMaterial({vertexShader:He,fragmentShader:Ee,uniforms:M,side:e.DoubleSide});return h.add(new e.Mesh(w,A)),A});return{scene:h,camera:z,orbitTarget:v,update({localFrame:w,light:S,pass:M}){let A=w*Math.PI/60;z.position.set(2.58*Math.sin(A),.78,2.58*Math.cos(A)),z.lookAt(v);for(let C of k)C.uniforms.turn.value=S,C.uniforms.mode.value=["final","clay","mesh","ids","effects"].indexOf(M),C.wireframe=M==="mesh"},render({light:w}){y.update(w),t.render(h,z)},dispose(){y.dispose();for(let w of[m,f,a,o,...k,...l])w.dispose();for(let w of l)w.image.close()}}}var Te=e=>Math.floor((e+.5)*30/24);function et(e,t){let u=new Float64Array(6900),i=new Float64Array(2300*3),c=0;function n(){u.fill(0);for(let x=0;x<2300;x++)i.set(e.subarray(x*6,x*6+3),x*3);c=0}return n(),function(r,g){for(c>r*12&&n();c<(r+1)*12;){let o=Math.floor(c/12)/30+c%12/360;for(let h=0;h<2300;h++){let z=o-e[h*6+3];if(z<0)continue;let v=e[h*6+5],f=h*3;i[f]+=(.61-v*i[f])/360,i[f+1]+=(-9.81-v*i[f+1])/360,i[f+2]-=v*i[f+2]/360;for(let y=f;y<f+3;y++)u[y]+=i[y]/360;if(u[f+1]<0&&(i[f]*=.72,i[f+1]*=-.38,i[f+2]*=.72,u[f+1]*=-.38),c>=r*12&&z<e[h*6+4]){let y=2.8*(1-z/e[h*6+4])**2;g(u[f],u[f+1],u[f+2],y,0)}}c++}let m=r/30-.32,l=m<0?.18-m*2:(1-Math.exp(-m*2.2))*6.2,a=m<0?.3:2.9*Math.exp(-4*m),s=(r+Math.min(r,16))*6200,d=2*Math.exp(-Math.abs(m)*16);for(let o=0;o<6200;o++){let h=o*2*Math.PI/6199,z=l*(1+.007*Math.sin(47*h+m*3)+.004*Math.sin(81*h))+t[s+o];if(g(z*Math.cos(h),.013+.04*Math.sin(13*h+m*8),z*Math.sin(h),0,a),m<.2){let v=o*6/6199,f=Math.sin(v*4+m*30)*Math.sin(v*15)*.043+t[s+6200+o];g(f,v,0,0,d)}}}}var tt=`
attribute vec2 energy;
varying vec2 flux;
uniform float turn;
void main(){
  vec4 clip=projectionMatrix*modelViewMatrix*vec4(position,1.);
  vec2 pixel=(clip.xy/clip.w*.5+.5)*vec2(1280.,720.);
  pixel=floor(pixel*vec2(1.,-1.))*vec2(1.,-1.)+vec2(.5,-.5);
  clip.xy=(pixel/vec2(640.,360.)-1.)*clip.w;
  gl_Position=clip;
  gl_PointSize=1.;
  // Neutral emission at zero. A moved inspection light grazes the spark cloud.
  vec2 direction=vec2(sin(turn),cos(turn)-1.);
  float gain=1.+.25*dot(normalize(position.xz+vec2(.001)),direction);
  flux=energy*gain;
}`;async function Ie({THREE:e,renderer:t,assetURL:u}){let i=async(y,k)=>{let w=await fetch(u("data/salt-circuit/sim/"+y+".bin"));if(!w.ok)throw Error("Missing emitter data "+y);return new k(await w.arrayBuffer())},[c,n]=await Promise.all([i("sparks",Float64Array),i("noise",Float32Array)]),x=et(c,n),r=new e.Scene,g=new e.PerspectiveCamera(2*Math.atan(360/1400)*180/Math.PI,16/9,1,100);g.projectionMatrix.elements[8]=.08,g.projectionMatrix.elements[9]=(158.4-238)/360,g.projectionMatrixInverse.copy(g.projectionMatrix).invert();let m=new e.Vector3,l=new e.BufferGeometry,a=2300*24+6200*2,s=new e.BufferAttribute(new Float32Array(a*3),3),d=new e.BufferAttribute(new Float32Array(a*2),2);l.setAttribute("position",s),l.setAttribute("energy",d);let o=new e.ShaderMaterial({uniforms:{turn:{value:0}},vertexShader:tt,fragmentShader:"varying vec2 flux; void main(){gl_FragColor=vec4(flux,0.,1.);}",blending:e.AdditiveBlending,transparent:!0,depthWrite:!1}),h=new e.Points(l,o);h.frustumCulled=!1,r.add(h);let z=0;function v(y,k,w,S,M){s.setXYZ(z,y,k,-w),d.setXY(z++,S,M),S&&(s.setXYZ(z,y,-k,-w),d.setXY(z++,S*.1,0))}let f=ot(e,t);return{scene:r,camera:g,orbitTarget:m,update({localFrame:y,light:k,pass:w}){g.position.set(0,1.87,11),g.quaternion.identity(),o.uniforms.turn.value=k,z=0,x(Te(y),v),l.setDrawRange(0,z),s.needsUpdate=d.needsUpdate=!0,f.mode.value=["final","clay","mesh","ids","effects"].indexOf(w)},render(){let y=t.getRenderTarget();t.setRenderTarget(f.field),t.render(r,g),f.draw(y)},dispose(){l.dispose(),o.dispose(),f.dispose()}}}function ot(e,t){let u=[];function i(S,M){let A=new e.WebGLRenderTarget(S,M,{type:e.HalfFloatType,depthBuffer:!1});return u.push(A),A}let c=i(1280,720),n=i(1280,720),x=i(320,180),r=i(320,180),g=i(320,180),m=i(320,180),l=new e.Scene,a=new e.Camera,s=new e.Mesh(new e.PlaneGeometry(2,2),null);s.frustumCulled=!1,l.add(s);let d={field:{value:c.texture},narrow:{value:g.texture},broad:{value:m.texture},inputField:{value:null},stepUV:{value:new e.Vector2},mode:{value:0}};function o(S){return new e.ShaderMaterial({uniforms:d,depthTest:!1,depthWrite:!1,vertexShader:"varying vec2 st;void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}",fragmentShader:`varying vec2 st;
      uniform sampler2D field,narrow,broad,inputField;
      uniform vec2 stepUV; uniform int mode;
      void main(){${S}}`})}function h(S){let M=Math.round(S*4),A=p=>Math.exp(-.5*(p/S)**2),C=1;for(let p=1;p<=M;p++)C+=2*A(p);let P="vec4 sum=texture2D(inputField,st)/"+C+";";for(let p=1;p<=M;p+=2){let b=A(p),F=p===M?0:A(p+1),D=(p+F/(b+F)).toFixed(6);P+="sum+=(texture2D(inputField,st+stepUV*"+D+")+texture2D(inputField,st-stepUV*"+D+"))*"+((b+F)/C).toFixed(8)+";"}return o(P+"gl_FragColor=sum;")}let z=o(`
    vec3 color=texture2D(inputField,st).rgb;
    vec2 stepUV=1./vec2(1280.,720.);
    vec3 filtered=vec3(0.);
    for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
      vec3 other=texture2D(inputField,st+vec2(i,j)*stepUV).rgb;
      filtered+=other*(i==0?2.:1.)*(j==0?2.:1.)/16.;
    }
    vec3 luma=vec3(.2126,.7152,.0722);
    vec3 mixed=mix(color,filtered,.72);
    if(mode==0) color=mixed+dot(color-mixed,luma)*.9;
    gl_FragColor=vec4(color,1.);`),v=o(`
    vec4 sum=vec4(0.);
    for(int i=-1;i<=1;i+=2)for(int j=-1;j<=1;j+=2)
      sum+=texture2D(field,st+vec2(i,j)/vec2(1280.,720.));
    gl_FragColor=sum*.25;`),f=h(2),y=h(11),k=o(`
    vec2 sum=vec2(0.);
    for(int i=-3;i<=3;i++)for(int j=-3;j<=3;j++){
      vec2 v=vec2(i,j);
      sum+=texture2D(field,st+v/vec2(1280.,720.)).rg*exp(-dot(v,v)/1.4112)/4.4335;
    }
    vec2 halo=texture2D(narrow,st).rg*2.+texture2D(broad,st).rg*8.;
    vec2 energy=sum+halo;
    vec3 rgb=energy.x*vec3(1.,.27,.038)+energy.y*vec3(.05,.54,.9);
    vec3 color=sqrt(1.-exp(-rgb));
    // Match the dark toe of the two encoded passes. Keep isolated spark cores visible.
    color=max(vec3(0.),color-vec3(.0155));
    if(mode==1) color=vec3(sqrt(1.-exp(-sum.x-sum.y)));
    if(mode==2) color=vec3(step(.001,sum.x+sum.y));
    if(mode==3) color=vec3(step(.001,sum.x),step(.001,sum.y),step(.001,sum.y));
    if(mode==4) color=sqrt(1.-exp(-vec3(halo.x,halo.y,halo.y)));
    gl_FragColor=vec4(color,1.);`);function w(S,M){s.material=S,t.setRenderTarget(M),t.render(l,a)}return{field:c,mode:d.mode,draw(S){w(v,x);for(let[M,A]of[[f,g],[y,m]])d.inputField.value=x.texture,d.stepUV.value.set(1/320,0),w(M,r),d.inputField.value=r.texture,d.stepUV.value.set(0,1/180),w(M,A);w(k,n),d.inputField.value=n.texture,w(z,S)},dispose(){for(let S of[...u,v,f,y,k,z,s.geometry])S.dispose()}}}function se(e,t){let u=new Map,i=a=>new e.Vector3(...a);function c(a,s,d){d&&a.applyMatrix4(d);let o=a.index?a.toNonIndexed():a,h=u.get(s)||{p:[],n:[]};u.set(s,h);for(let[z,v]of[["p","position"],["n","normal"]]){let f=o.getAttribute(v);for(let y=0;y<f.count;y++)h[z].push(f.getX(y),f.getY(y),f.getZ(y))}o!==a&&o.dispose(),a.dispose()}function n(a,s,d){d||(d=Array.from({length:a.length-2},(h,z)=>[0,z+1,z+2]).flat());let o=new e.BufferGeometry;o.setAttribute("position",new e.Float32BufferAttribute(d.flatMap(h=>a[h]),3)),o.computeVertexNormals(),c(o,s)}function x(a,s,d){let o=a.map(i),h=o[1].clone().sub(o[0]).cross(o.at(-1).clone().sub(o[0])).normalize(),z=o[1].clone().sub(o[0]).normalize(),v=h.clone().cross(z),f=o.map(S=>new e.Vector2(S.dot(z),S.dot(v))),y=e.ShapeUtils.triangulateShape(f,[]).flat();if(["enamel","edge","fold","rim"].includes(d.name)&&y.length){let b=function(F,D){let V=F.clone().addScaledVector(S,p(F)),I=p(F.clone().addScaledVector(z,.003))-p(F.clone().addScaledVector(z,-.003)),G=p(F.clone().addScaledVector(v,.003))-p(F.clone().addScaledVector(v,-.003)),j=D.clone().addScaledVector(z,-I/.006).addScaledVector(v,-G/.006).normalize();A.push(...V.toArray()),C.push(...j.toArray())},S=i(s).normalize().negate(),M=new e.BufferGeometry,A=[],C=[],P=F=>{let D=1e6;for(let V=0;V<o.length;V++){let I=o[(V+1)%o.length].clone().sub(o[V]),G=Math.max(0,Math.min(1,F.clone().sub(o[V]).dot(I)/Math.max(1e-10,I.lengthSq())));D=Math.min(D,F.distanceTo(o[V].clone().addScaledVector(I,G)))}return D},p=F=>.011*(1-Math.exp(-P(F)/.037));for(let F=0;F<y.length;F+=3){let[D,V,I]=y.slice(F,F+3).map(L=>o[L]),G=V.clone().sub(D).cross(I.clone().sub(D)).normalize();G.dot(S)<0&&([V,I]=[I,V],G.negate());let j=Math.max(2,Math.min(12,Math.ceil(Math.max(D.distanceTo(V),D.distanceTo(I),V.distanceTo(I))/.11))),B=(L,q)=>D.clone().multiplyScalar(1-(L+q)/j).addScaledVector(V,L/j).addScaledVector(I,q/j);for(let L=0;L<j;L++)for(let q=0;q<j-L;q++)b(B(q,L),G),b(B(q+1,L),G),b(B(q,L+1),G),q+L<j-1&&(b(B(q+1,L),G),b(B(q+1,L+1),G),b(B(q,L+1),G))}M.setAttribute("position",new e.Float32BufferAttribute(A,3)),M.setAttribute("normal",new e.Float32BufferAttribute(C,3)),c(M,d)}else n(a,d,y);let w=a.map(S=>S.map((M,A)=>M+s[A]));n(w,d,y.slice().reverse());for(let S=0;S<a.length;S++){let M=(S+1)%a.length;n([a[S],a[M],w[M],w[S]],d)}}function r(a,s,d,o=[0,0,0]){let h=new e.Matrix4().compose(i(a),new e.Quaternion().setFromEuler(new e.Euler(...o)),new e.Vector3(1,1,1));c(new e.BoxGeometry(...s),d,h)}function g(a,s,d,o,h=12,z=d){let v=i(s).sub(i(a));if(v.lengthSq()<1e-10)return;let f=new e.Matrix4().compose(i(a).lerp(i(s),.5),new e.Quaternion().setFromUnitVectors(new e.Vector3(0,1,0),v.clone().normalize()),new e.Vector3(1,1,1));c(new e.CylinderGeometry(z,d,v.length(),h),o,f)}function m(a,s,d=72){let o=new e.LatheGeometry(a.map(([h,z])=>new e.Vector2(z,h)),d);o.rotateZ(-Math.PI/2),c(o,s)}function l(){for(let[a,s]of u){let d=new e.BufferGeometry;d.setAttribute("position",new e.Float32BufferAttribute(s.p,3)),d.setAttribute("normal",new e.Float32BufferAttribute(s.n,3));let o=new e.Mesh(d,a);o.castShadow=!0,o.receiveShadow=!0,o.name=a.name,t.add(o)}u.clear()}return{append:c,face:n,slab:x,rod:g,box:r,lathe:m,finish:l}}function Le(e){let t={enamel:[15821076,.31,.11],fold:[14964751,.39,.11],edge:[16615224,.31,.1],underside:[7025180,.7,.04],arch:[3286815,.81,.01],rubber:[3158322,.89,.01],tread:[3684152,.83,.01],sidewall:[3685181,.56,.02],bead:[11117722,.52,.37],rim:[15229209,.4,.2],steel:[6711399,.43,.6],hub:[4343110,.42,.52],frame:[2698026,.48,.32],vent:[2106662,.7,.15],cabin:[1580317,.89,.02],glass:[3490121,.15,.25],windshield:[2700090,.21,.19],lamp:[11978441,.17,.32],chrome:[11974836,.3,.65],spring:[11689008,.38,.45],seat:[3487802,.88,.01]},u={};for(let[i,[c,n,x]]of Object.entries(t)){let r=["enamel","fold","edge","rim"].includes(i),g=["glass","windshield"].includes(i),m=new e.MeshPhysicalMaterial({color:c,roughness:n,metalness:x,side:e.DoubleSide,clearcoat:r?.48:g?.85:0,clearcoatRoughness:r?.21:.13,transparent:g,opacity:g?i==="glass"?.55:.3:1,depthWrite:!g});g&&(m.forceSinglePass=!0),m.name=i,u[i]=m}return u}var he=`
float hash12(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash12(i),hash12(i+vec2(1,0)),f.x),mix(hash12(i+vec2(0,1)),hash12(i+1.),f.x),f.y);}
float fb(vec2 p){return noise2(p)*.55+noise2(p*2.12)*.28+noise2(p*4.23)*.13+noise2(p*8.1)*.04;}
`;function Ne(e,t,u,i,c,n){let x=new e.ShaderMaterial({uniforms:c,vertexShader:`
 varying vec3 P;
 void main(){P=(modelMatrix*vec4(position,1)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(P,1);}
 `,fragmentShader:`
 varying vec3 P;uniform float chase,lightAngle,phase;
 uniform mat4 shadowMatrix,toRig;uniform sampler2D tireShadow,crust;
 uniform int mode;
 ${he}
 float shadow(){
   vec4 clip=shadowMatrix*vec4(P,1);vec3 s=clip.xyz/clip.w*.5+.5;
   if(any(lessThan(s.xy,vec2(0)))||any(greaterThan(s.xy,vec2(1))))return 0.;
   float blocked=0.;
   for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)blocked+=step(texture2D(tireShadow,s.xy+vec2(float(x),float(y))*.0019).r+.001,s.z);
   return blocked/9.;
 }
 void main(){
   vec2 g=P.xz;float distanceXZ=length(cameraPosition.xz-g);
   float fade=1.-smoothstep(30.,170.,distanceXZ);
   float fineLod=1.-smoothstep(.011,.09,max(fwidth(g.x),fwidth(g.y)));
   float grain=(fb(g*10.)-.5)*fade;float fine=(noise2(g*77.)-.5)*fineLod;
   float vein=fb(g*vec2(1.9,.64)+vec2(fb(g*2.1)*1.4,0));
   float bl=fb(g*vec2(6.,1.3));float cracks=smoothstep(.56,.77,vein*.77+bl*.23)*fade;
   float v=grain*.26+fine*.13+(fb(g*.66)-.5)*.094*fade;
   vec3 rgb=vec3(.842,.831,.821)+vec3(v);
   rgb=mix(rgb,vec3(.69,.49,.38)+grain*.26,cracks*.82);
   vec3 crusty=texture2D(crust,g/1.28+vec2(.11,.32)+vec2(fb(g*.49),fb(g*.31+6.))*.37).rgb;
   vec3 crusty2=texture2D(crust,mat2(.86,.51,-.51,.86)*g/2.72).rgb;
   float terrainLuma=mix(crusty.g,crusty2.g,.25);
   rgb=vec3(.852,.845,.838)+(terrainLuma-.816)*vec3(.83,.91,.99)+fine*.043;
   float ore=smoothstep(.086,.45,crusty.r*.53+crusty2.r*.27+cracks*.12);
   rgb=mix(rgb,vec3(.78,.59,.46)+(terrainLuma-.82)*.8,ore*.64*fade);
   if(chase<.5){
     for(int i=0;i<5;i++){
       float lane=-3.4+float(i)*1.14;
       float off=g.x-lane+.048*sin(g.y*.83+lane);
       float shoulder=exp(-pow((abs(off)-.17)/.093,2.))*fade;
       float tread=pow(.5+.5*cos(36.*(g.y+abs(off)*.70)),3.);
       rgb-=shoulder*vec3(.040,.094,.129)*(.5+.5*bl);
       rgb-=exp(-pow(off/.27,2.))*.034*vec3(.85,.91,1.)*tread*fade;
     }
   }
   if(chase>.5){
     float brush=fb(vec2(g.x*4.,g.y*.16));float stria=noise2(vec2(g.x*79.,g.y*1.8));
     float path=exp(-pow(abs(g.x)/5.8,2.));
     float bands=fb(vec2(g.x*1.8,g.y*.017));
     rgb=vec3(.764,.770,.788)+vec3(grain*.028+fine*.030+(brush-.5)*.12*fade+(bands-.5)*.24*fade);
     rgb+=(terrainLuma-.81)*.46*fade;
     rgb-=vec3(.065,.057,.037)*smoothstep(-2.,-12.,g.x);
     float many=fb(vec2(g.x*13.,g.y*.036));
     rgb+=(many-.5)*.088*fade;
     rgb-=vec3((1.-path)*.05);
     float grooves=0.;float ridges=0.;
     for(int j=-1;j<=1;j+=2){float s=float(j);
       float off=g.x-s*(1.15+.04*sin(g.y*.22)+.028*sin(g.y*.34+.6))-.0014*g.y;
       float track=(1.-smoothstep(.13,.23,abs(off)));
       float flank=exp(-pow((abs(off)-.22)/.07,2.));
       grooves+=track; ridges+=flank;
     }
     float centerTrack=exp(-pow((g.x-.05)/.24,2.));
     float tread=.5+.5*cos((g.x*9.+g.y)*51.);
     float channels=pow(.5+.5*cos(g.x*260.),3.);
     rgb-=grooves*vec3(.28,.28,.26)*(.68+.39*channels+.27*tread)*fade;
     rgb-=centerTrack*vec3(.15,.13,.10)*(.3+channels)*fade;
     rgb+=ridges*vec3(.072,.042,.01)*(brush+.45)*fade;
     rgb=mix(rgb,vec3(.70,.62,.55)+v*.5,clamp((path*.15+grooves*.13)*fade,0.,1.));
     rgb+=(stria-.5)*.038*fade;
   }
   vec3 local=(toRig*vec4(P,1)).xyz;
   float ambient=exp(-pow(local.x/.98,4.)-pow(local.z/1.85,4.));
   rgb*=1.-.25*ambient;
   float sh=shadow();rgb=mix(rgb,rgb*vec3(.30,.34,.42),.91*sh);
   rgb+=vec3(.017,.009,-.008)*sin(lightAngle);
   if(mode==1)rgb=vec3(.67+v*.32)*(1.-sh*.44);
   if(mode==2){vec2 grid=abs(fract(g*2.)-.5)/max(fwidth(g)*2.,.0001);rgb=mix(vec3(.1,.22,.22),vec3(.32,.65,.60),1.-smoothstep(0.,.75,min(grid.x,grid.y)));}
   if(mode==3)rgb=vec3(.20,.37,.58);
   if(mode==4)rgb=vec3(.012);
   gl_FragColor=vec4(rgb,1);
 }`}),r=new e.PlaneGeometry(3600,3600);r.rotateX(-Math.PI/2),r.translate(0,u?-.065:-.01,0);let g=new e.Mesh(r,x);g.name="Evaporite floor",t.add(g);let m=new e.PlaneGeometry(31,u?128:48,230,u?260:104);m.rotateX(-Math.PI/2),u&&m.translate(0,0,-12);let l=m.getAttribute("position");for(let D=0;D<l.count;D++){let V=l.getX(D),I=l.getZ(D),G=.008*Math.sin(V*13+Math.sin(I*4))+.005*Math.cos(I*7.2+V*2.4);for(let j of u?[-1.15,1.15]:[-3.4,-2.26,-1.12,.02,1.16]){let B=V-j+.031*Math.sin(I*.24+j),L=Math.abs(B);G-=.033*Math.exp(-Math.pow(B/.16,2)),G+=.021*Math.exp(-Math.pow((L-.19)/.055,2))*(.8+.2*Math.sin(I*14+j))}l.setY(D,G+(u?0:.055))}m.computeVertexNormals();let a=new e.Mesh(m,x);if(a.name="Cut salt crust",t.add(a),u)return;let[s,d,o,h,z,v]=i.base,f=Math.cos,y=Math.sin,k=new e.Vector3(-y(s)*d+f(s)*o,h,f(s)*d+y(s)*o),w=[],S=[],M=[],A=2600,C=Array.from({length:35},(D,V)=>V/34).concat([1.035,1.07]);function P(D,V,I){let G=Math.max(0,Math.min(38,Math.round(V*38))),j=Math.max(0,Math.min(639,Math.round(D/2)));return n[(G*640+j)*2+I]/255}let p=D=>Math.sin(D*2.288)*.45+Math.sin(D*.76)*.33+Math.sin(D*.17)*.22;for(let D=0;D<=A;D++){let V=D/A*Math.PI*2-Math.PI,I=y(s+V),G=-f(s+V),j=640+v*Math.tan(V),B=Math.max(0,Math.min(1276,j)),L=Math.floor(B/4),q=B/4-L,Y=(360-(i.mesa[L][1]*(1-q)+i.mesa[Math.min(L+1,i.mesa.length-1)][1]*q))/v,W=(Y*f(z)-y(z))/(Y*y(z)+f(z))*Math.cos(V),O=835+33*Math.sin(V*9)+p(D)*1.4,Z=j>=0&&j<=1279&&Math.cos(V)>0,X=Z?Math.max(2,k.y+W*O):9+6*Math.sin(V*13)+3*Math.sin(V*23+2),T=1/(1+Math.exp((j-450)/160));for(let _=0;_<C.length;_++){let H=C[_],N=Z?P(B,H,0):.31+.18*p(D+_*.32),R=Z?P(B,H,1):.27+.09*p(D*.77+_*.32),U=.057*Math.exp(-H*6.2),oe=_>34?(_-34)*.056:0,re=N*(2.1+X*.12)*Math.pow(Math.sin(Math.min(1,H)*Math.PI),.63),ee=O*(.966-U+oe)+p(D*.64+_*.19)*.99+re,ie=H*X+(_>0&&_<34?.17*p(D+2*_):0);w.push(k.x+I*ee,ie,k.z+G*ee);let K=1-T*.85,E=.44+R*.77-.12*N,Q=E+.106*K,ce=E-.113*K,pe=E-.188*K;if(H<.22&&(Q+=.045,ce+=.037,pe+=.033),T>.5&&(Q-=.02,ce-=.005,pe+=.007),S.push(Q,ce,pe),D&&_){let te=D*C.length+_;M.push(te-1,te,te-C.length,te-1,te-C.length,te-C.length-1)}}}let b=new e.BufferGeometry;b.setAttribute("position",new e.Float32BufferAttribute(w,3)),b.setAttribute("color",new e.Float32BufferAttribute(S,3)),b.setIndex(M);let F=new e.ShaderMaterial({side:e.DoubleSide,vertexColors:!0,uniforms:c,vertexShader:"varying vec3 vcol,wp;void main(){wp=position;vcol=color;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1);}",fragmentShader:`varying vec3 vcol,wp;uniform float lightAngle;uniform int mode;${he}
 void main(){float grit=fb(vec2((wp.x+wp.z)*.88,wp.y*1.3));float band=fb(vec2((wp.x+wp.z)*.045,wp.y*4.2));
 vec3 c=vcol+(grit-.5)*.087+(band-.5)*.08+.04*sin(lightAngle+wp.x*.012);
 if(mode==1)c=vec3(.57+grit*.1);if(mode==2)c=vec3(.13,.33,.33);if(mode==3)c=vec3(.60,.34,.22);if(mode==4)c=vec3(.012);
 gl_FragColor=vec4(c,1);}`});t.add(new e.Mesh(b,F))}function qe(e,t,u){let i=new e.SphereGeometry(1700,48,24),c=new e.ShaderMaterial({side:e.BackSide,depthWrite:!1,uniforms:u,vertexShader:"varying vec3 P;void main(){P=position;gl_Position=projectionMatrix*viewMatrix*vec4(cameraPosition+position,1);}",fragmentShader:`
 varying vec3 P;uniform sampler2D cloudDepth;uniform float chase,lightAngle;uniform int mode;
 ${he}
 vec2 weather(vec3 q){
    // Cross-sections of a distant rain bank in metric world coordinates.
    vec2 uv=vec2(.5+q.x/2730.,1.-q.y/773.);
    vec2 ext=max(-uv,uv-1.);float blend=smoothstep(.015,.16,max(ext.x,ext.y));
    return mix(texture2D(cloudDepth,clamp(uv,vec2(.001),vec2(.999))).rg,vec2(.38+.24*fb(q.xy*.006),.02),blend);
 }
 void main(){
  vec3 r=normalize(P);vec3 color;
  if(chase<.5){
    float elevation=clamp(r.y/.134,0.,1.85);
    color=vec3(.688,.732,.758)-vec3(.382,.227,.192)*pow(elevation,.89);
    color+=vec3(.024)*(fb(r.xz*75.+r.xy*60.)-.5);
    color=max(color,vec3(.17,.37,.46));
  }else{
   vec3 right=normalize(vec3(1.,0.,.039)),forward=normalize(vec3(.039,0.,-1.));
   float fd=dot(r,forward),u=dot(r,right)/max(.18,fd)-.060,v=r.y/max(.18,fd);
   vec2 sd=vec2(u-sin(lightAngle)*.42,v-.076);
   float d=length(sd),sn=exp(-d*8.),air=1./(1.+exp(-(sd.x+.18)*12.));
   color=mix(vec3(.26,.47,.63),vec3(.18+.58*air,.24+.30*air,.34+.10*air),exp(-max(0.,v)*4.));
   color+=vec3(.49,.32,.12)*sn+vec3(.48,.39,.31)*exp(-d*35.);
   vec3 shade=vec3(.046+sn*.47,.142+sn*.19,.229+sn*.09);
   float tau=0.,rim=0.;
   if(fd>.55){
     vec3 cam=vec3(dot(cameraPosition,right),cameraPosition.y,dot(cameraPosition,forward));
     vec3 rd=vec3(dot(r,right),r.y,fd);
     // The density hangs between irregular near and far surfaces. Integrate along
     // the ray. The reconstructed radial thickness varies with local extinction.
     float frontZ=2133.;
     vec3 center=cam+rd*((frontZ-cam.z)/fd);
     vec2 field=weather(center);
     float thick=3.+field.x*26.;float noise=fb(center.xy*.006);
     vec3 surface=cam+rd*((frontZ-cam.z-(noise-.5)*5.)/fd);
     for(int k=0;k<5;k++){
       float h=(float(k)+.5)/5.-.5;
       vec3 wp=surface+rd*(h*thick/fd);
       // Expand the interior around storm cells in the volume, with finer edge erosion.
       vec2 local=weather(wp);float n=fb(wp.xy*.042+wp.z*.018)-.5;
       tau+=clamp(local.x+n*.068,0.,1.)*.2;
       rim+=local.y*.2;
     }
   }else{tau=.32+fb(r.xz*10.+r.xy*9.)*.32;rim=.025;}
   vec3 rimColor=vec3(1.,.77,.55)*(.83+.17*cos(lightAngle));
   color=color*(1.-tau-rim)+shade*tau+rimColor*rim;
   float solar=exp(-dot(sd/vec2(.042,.016),sd/vec2(.042,.016)));
   float corona=pow(abs(sin(atan(sd.y,sd.x)*8.+.4)),4.)*.055*exp(-d*28.);
   color=mix(color,vec3(1.,.975,.902),clamp(solar*1.27,0.,1.))+vec3(corona,corona*.73,corona*.4)*.33;
  }
  if(mode==1)color=vec3(.68);if(mode==2||mode==4)color=vec3(.012);if(mode==3)color=vec3(.07,.15,.24);
  gl_FragColor=vec4(clamp(color,0.,1.),1);
 }`}),n=new e.Mesh(i,c);n.renderOrder=-25,n.frustumCulled=!1,t.add(n)}function Re(e,t,u,i){for(let[c,n]of Object.entries(t)){let x=["enamel","fold","edge","underside","arch","rubber","tread","sidewall","bead","rim","steel","hub","frame","vent","cabin","glass","windshield","lamp","chrome","spring","seat"].indexOf(c),r=["tread","rubber","sidewall"].includes(c),g=["enamel","fold","edge","rim"].includes(c),m=["glass","windshield"].includes(c);n.customProgramCacheKey=()=>[c,i].join("-"),n.onBeforeCompile=l=>{Object.assign(l.uniforms,u),l.vertexShader=`varying vec3 vRallyWorld,vRallyLocal;
`+l.vertexShader,l.vertexShader=l.vertexShader.replace("#include <worldpos_vertex>",`#include <worldpos_vertex>
     vRallyWorld=(modelMatrix*vec4(transformed,1.)).xyz;vRallyLocal=position;`),l.fragmentShader=`varying vec3 vRallyWorld,vRallyLocal;
       uniform mat4 shadowMatrix,toRig;
       uniform sampler2D tireShadow,coatCorrection;
       vec3 pigmentAt(vec3 P){
         vec3 q=clamp((P-vec3(-1.68,-.12,-2.9))/vec3(3.36,2.64,5.82),0.,1.);
         q.x=abs(q.x-.5)*2.;q*=vec3(20.,16.,29.);
         float iz=floor(q.z);
         vec2 st=(vec2(iz*21.+q.x,${x}.0*17.+q.y)+.5)/vec2(630.,357.);
         vec3 a=texture2D(coatCorrection,st).rgb;
         vec3 b=texture2D(coatCorrection,st+vec2(iz<29.?21./630.:0.,0.)).rgb;
         return exp2(mix(a,b,fract(q.z))*5.-2.5);
       }
       uniform highp sampler3D visibilityField;
       uniform float lightAngle;
       ${he}
       float contactShadow(vec3 P){
         vec4 clip=shadowMatrix*vec4(P,1);vec3 q=clip.xyz/clip.w*.5+.5;
         if(any(lessThan(q,vec3(0.)))||any(greaterThan(q,vec3(1.))))return 0.;
         vec2 texel=vec2(.0014);float s=0.;
         for(int k=0;k<4;k++){
           vec2 jitter=vec2((k==0||k==3)?.63:-.63,k<2?.63:-.63);
           s+=step(texture2D(tireShadow,q.xy+texel*jitter).r+.0006,q.z)*.25;
         }
         return s;
       }
`+l.fragmentShader,l.fragmentShader=l.fragmentShader.replace("#include <normal_fragment_maps>",`#include <normal_fragment_maps>
       vec3 worldN=inverseTransformDirection(normal,viewMatrix);
       vec3 surface=(toRig*vec4(vRallyWorld+worldN*.064,1.)).xyz;
       vec3 coord=(surface-vec3(-1.68,-.12,-2.9))/vec3(3.36,2.64,5.82);
       vec2 vis=texture(visibilityField,clamp(coord,.001,.999)).rg;
       float hemi=mix(vis.y,vis.x,clamp(worldN.y*.39+.63,0.,1.));
       float sunBlock=contactShadow(vRallyWorld+worldN*.012);
       vec3 fittedPigment=pigmentAt((toRig*vec4(vRallyWorld,1.)).xyz);
       diffuseColor.rgb*=fittedPigment;
       ${r?`
         float grain=noise2(vRallyLocal.yz*630.+vRallyLocal.x*319.);
         float radius=length(vRallyLocal.yz);float a=atan(vRallyLocal.z,vRallyLocal.y);
         float siping=sin(a*149.+vRallyLocal.x*9.)*.5+.5;
         float molded=(1.-smoothstep(.0005,.003,abs(radius-(.444+floor((radius-.444)/.011+.5)*.011))))*
             smoothstep(.416,.440,radius)*(1.-smoothstep(.49,.52,radius));
         diffuseColor.rgb*=.83+.30*grain+.10*molded;
         float onTop=smoothstep(-.25,.90,worldN.y)*(.65+.35*grain);
         float dust=onTop*(.45+.38*siping);
         diffuseColor.rgb+=vec3(.066,.071,.071)*dust*(1.-sunBlock*.83);
         roughnessFactor=clamp(roughnessFactor+.08*grain-.085*molded,.3,.95);
       `:""}
       ${g?`
         float grain=noise2(vRallyLocal.xz*1220.+vRallyLocal.y*855.);
         roughnessFactor*=.96+grain*.10;
         diffuseColor.rgb*=.975+.045*grain;
       `:""}
     `),l.fragmentShader=l.fragmentShader.replace("#include <aomap_fragment>",`#include <aomap_fragment>
       reflectedLight.directDiffuse*=1.-.88*sunBlock;
       reflectedLight.directSpecular*=1.-.98*sunBlock;
       reflectedLight.indirectDiffuse*=mix(.095,1.,pow(hemi,1.45));
       reflectedLight.indirectSpecular*=mix(.12,1.,hemi*hemi);
     `),r&&(l.fragmentShader=l.fragmentShader.replace("#include <opaque_fragment>",`
       float radialFraction=smoothstep(.327,.46,radius)*(1.-smoothstep(.55,.63,radius));
       float exposed=abs(worldN.x)*(.44+.56*max(.0,worldN.y))+.63*max(0.,worldN.y);
       float grazing=pow(1.-abs(dot(worldN,normalize(cameraPosition-vRallyWorld))),2.);
       float powderReflect=(.029+.085*radialFraction)*pow(clamp(exposed,0.,1.),1.1)+.087*max(0.,worldN.y);
       outgoingLight+=vec3(.93,.98,1.)*(powderReflect+.041*grazing)*(.42+.58*hemi)*(1.-.73*sunBlock);
       #include <opaque_fragment>`)),m&&(l.fragmentShader=l.fragmentShader.replace("#include <opaque_fragment>",`
       vec3 V=normalize(cameraPosition-vRallyWorld);float fres=pow(1.-abs(dot(worldN,V)),3.);
       outgoingLight+=vec3(.015,.023,.030)*(.15+.68*fres);
       diffuseColor.a=clamp(diffuseColor.a+fres*.34,.1,.94);
       #include <opaque_fragment>`))}}}function Ue(e,t,u=1,i=!1){let c=new e.Group,n=se(e,c);n.lathe([[-.205,.3],[-.216,.37],[-.21,.46],[-.193,.52],[-.161,.566],[-.115,.589],[0,.603],[.115,.589],[.161,.566],[.193,.52],[.21,.46],[.216,.37],[.205,.3],[-.205,.3]],t.rubber),i&&n.lathe([[-.214,.39],[-.202,.5],[-.172,.576],[-.118,.619],[0,.635],[.118,.619],[.172,.576],[.202,.5],[.214,.39]],t.sidewall);for(let l of[-1,1]){for(let[a,s]of[[.325,.009],[.369,.004],[.391,.002],[.408,.002],[.473,.002],[.491,.002]]){let d=l*(a>.46?.207:.216);n.lathe([[d,a-s],[d+l*.002,a-s],[d+l*.002,a+s],[d,a+s]],t.sidewall)}n.lathe([[l*.203,.339],[l*.216,.33],[l*.212,.302],[l*.197,.291],[l*.14,.276]],t.bead)}let x=(l,a,s)=>[l,a*Math.cos(s),a*Math.sin(s)];for(let l=0;l<30;l++)for(let a of[-1,1]){let s=(l+(a>0?.3:0))*Math.PI*2/30,d=[[-.018,-.051,.608],[.066,-.067,.604],[.161,-.008,.578],[.206,.027,.529],[.207,.106,.526],[.157,.079,.581],[.074,.014,.606],[-.018,.038,.61]],o=d.map(([v,f,y])=>x(v*a,y-.01,s+f*a)),h=d.map(([v,f,y])=>x(v*a,y+.032,s+f*a)),z=d.map(([v,f,y])=>x((.088+(v-.088)*.93)*a,y+.04,s+(f*.86+.003)*a));for(let v=0;v<z.length;v++){let f=(v+1)%z.length;n.face([h[v],h[f],o[f],o[v]],t.rubber),n.face([z[v],z[f],h[f],h[v]],t.tread)}n.face(z,t.tread,[0,1,6,0,6,7,1,2,5,1,5,6,2,3,4,2,4,5])}let r=u;n.lathe([[-r*.198,.284],[-r*.175,.293],[r*.156,.284],[r*.203,.299],[r*.207,.323],[r*.195,.33]],t.rim),n.lathe([[r*.096,.275],[r*.115,.263],[r*.139,.254],[r*.15,.238]],t.rim),n.lathe([[r*.08,0],[r*.083,.264],[r*.092,.27]],t.frame);let g=new e.Shape;g.absarc(0,0,.29,0,Math.PI*2,!1);for(let l=0;l<6;l++){let a=l*Math.PI/3+.18,s=new e.Path;s.absarc(.198*Math.cos(a),.198*Math.sin(a),.037,0,Math.PI*2,!0),g.holes.push(s)}let m=new e.ExtrudeGeometry(g,{depth:.018,bevelEnabled:!0,bevelSegments:1,bevelSize:.003,bevelThickness:.002,curveSegments:14});m.rotateY(r*Math.PI/2),m.translate(r*.125,0,0),n.append(m,t.rim),n.lathe([[r*.133,.11],[r*.173,.095],[r*.198,.065],[r*.198,0]],t.hub,20);for(let l=0;l<6;l++){let a=l*Math.PI/3,s=.091*Math.cos(a),d=.091*Math.sin(a);n.rod([r*.155,s,d],[r*.182,s,d],.014,t.chrome,6)}n.lathe([[-r*.195,0],[-r*.194,.083],[-r*.18,.106],[-r*.137,.12]],t.hub,48),n.lathe([[-r*.121,.072],[-r*.118,.203],[-r*.11,.217],[-r*.1,.219]],t.frame,48);for(let l=0;l<24;l++){let a=l*Math.PI/12,s=.31*Math.cos(a),d=.31*Math.sin(a);n.rod([r*.207,s,d],[r*.214,s,d],.0048,t.chrome,6)}for(let l=0;l<5;l++){let a=l*Math.PI*2/5,s=.066*Math.cos(a),d=.066*Math.sin(a);n.rod([-r*.212,s,d],[-r*.194,s,d],.013,t.chrome,6)}return n.finish(),c}function rt(e,t,u,i){let[c,n,x,r,g,m]=e,l=Math.cos(c),a=Math.sin(c),s=Math.cos(g),d=Math.sin(g),o=[-a*n+l*x,r,l*n+a*x],h=(t-640)/m,z=(360-u)/m,v=[h*l+z*d*a+s*a,z*s-d,h*a-z*d*l-s*l],f=(i-o[0])/v[0];return[i,o[1]+f*v[1],o[2]+f*v[2]]}function at(e,t,u,i){let c=se(e,u),n=([p,b,F])=>rt(i,p,b,-F),x=p=>[-p[0],p[1],p[2]];function r(p,b,F=.025){let D=p.map(n);c.slab(D,[F,0,0],b),c.slab(D.map(x),[-F,0,0],b)}function g(p,b){let F=p.map(n);for(let D=1;D<F.length;D++)c.face([F[D-1],F[D],x(F[D]),x(F[D-1])],b)}function m(p,b,F){for(let D=0;D<p.length;D++){let V=(D+1)%p.length;r([p[D],p[V],b[V],b[D]],F,.009)}}function l(p,b,F){let D=n(p),V=x(D);c.face([D,V,[V[0],V[1]-b,V[2]],[D[0],D[1]-b,D[2]]],F)}let a=[[387,317,.74],[390,308,.75],[476,305,.78],[492,300,.77],[523,264,.66],[557,243,.64],[588,233,.56],[580,249,.71],[554,324,.84],[571,403,.82],[563,418,.8],[512,408,.81],[478,334,.8],[464,322,.79]];r(a,t.enamel),r([[510,408,.81],[563,418,.8],[574,454,.7],[547,454,.68],[524,433,.77]],t.fold),g(a.slice(0,8),t.enamel),g([[389,317,.74],[465,322,.77],[481,343,.78],[456,350,.59],[399,334,.59]],t.underside),r([[578,307,.79],[705,313,.82],[700,336,.85],[568,328,.86],[558,325,.845]],t.edge),r([[558,325,.845],[568,329,.86],[700,337,.85],[695,395,.84],[678,433,.81],[571,408,.82],[558,346,.85]],t.enamel),r([[571,411,.82],[679,434,.81],[670,456,.7],[579,452,.7],[563,420,.79]],t.fold),r([[575,416,.825],[613,425,.81],[648,449,.744],[585,443,.75]],t.enamel),g([[547,455,.68],[579,453,.7],[667,461,.69],[695,434,.7]],t.underside);let d=[[576,305,.795],[583,252,.705],[589,245,.65],[652,244,.64],[665,249,.659],[707,308,.79],[692,314,.817],[605,311,.81]],o=[[580,301,.803],[588,253,.711],[594,249,.686],[655,250,.675],[662,255,.69],[700,306,.785],[687,311,.802],[606,308,.814]],h=[[585,300,.8],[592,256,.714],[598,254,.704],[653,255,.696],[658,258,.699],[693,303,.785],[685,307,.8],[610,306,.811]];m(d,o,t.edge),m(o,h,t.frame),r(h,t.glass,.002),r([[592,302,.808],[598,254,.711],[604,254,.709],[599,305,.815]],t.frame,.002),r([[555,264,.809],[535,267,.81],[523,291,.847],[548,292,.846]],t.frame);for(let p=0;p<6;p++)r([[534-p*1.5,269+p*3,.878],[553-p*1.2,269+p*3,.88],[552-p*1.2,270+p*3,.885],[534-p*1.5,270+p*3,.885]],t.steel,.002);let z=[[558,242,.63],[578,231,.58],[601,227,.56],[671,228,.55],[689,231,.55],[706,245,.58],[738,302,.65],[723,310,.69],[677,251,.62],[665,244,.62],[591,244,.67]];r(z,t.enamel),g(z.slice(0,5),t.enamel),r([[651,240,.665],[674,234,.61],[689,240,.552],[733,305,.656],[721,314,.75],[707,308,.8],[665,251,.693]],t.enamel),r([[666,251,.704],[672,252,.686],[716,306,.78],[712,309,.802]],t.edge,.008);let v=[[689,239,.546],[727,307,.649]],f=[n(v[0]),n(v[1])],y=n([697,246,.501]),k=n([732,301,.587]);c.face([f[0],x(f[0]),x(y),y],t.frame),c.face([f[1],x(f[1]),x(k),k],t.frame);for(let p of[b=>b,x])c.face([f[0],f[1],k,y].map(p),t.frame);g([[697,246,.501],[732,301,.587]],t.windshield),c.box([0,2.123,-.02],[1.11,.054,.99],t.cabin),c.box([0,1.633,.69],[1.28,.16,.43],t.cabin,[-.08,0,0]),c.box([0,1.16,-.39],[1.24,.13,1.37],t.frame),c.slab([[-.57,1.5,-.76],[.57,1.5,-.76],[.5,2.03,-.64],[-.5,2.03,-.64]],[0,0,-.027],t.cabin);for(let p of[-1,1]){let b=.31*p;c.box([b,1.27,-.19],[.46,.13,.55],t.seat),c.box([b,1.58,-.48],[.4,.58,.17],t.seat,[.15,0,0]),c.box([b,1.9,-.5],[.26,.23,.13],t.cabin,[.1,0,0]);for(let D of[-.092,.092])c.rod([b+D,1.82,-.419],[b+D,1.4,-.348],.018,t.frame,6);c.rod([p*.55,1.59,-.57],[p*.48,2.085,-.35],.023,t.hub),c.rod([p*.48,2.08,-.35],[p*.44,2.08,.39],.024,t.steel),c.rod([p*.44,2.08,.39],[p*.56,1.6,.91],.023,t.frame),c.rod([p*.51,2.07,-.5],[-p*.42,1.45,-.5],.023,t.hub);let F=(D,V,I,G)=>{let j=n(D),B=n(V);j[0]*=p,B[0]*=p,c.rod(j,B,I,G,12)};F([640,254,.52],[674,301,.53],.011,t.chrome),F([625,256,.55],[614,298,.58],.009,t.steel),F([637,254,.53],[658,277,.53],.008,t.chrome),c.rod([p*.36,1.738,.9],[p*.53,1.742,.89],.009,t.frame,8)}let w=new e.TorusGeometry(.136,.014,9,36);w.rotateX(-.41),w.translate(-.31,1.72,.48),c.append(w,t.frame),c.rod([-.31,1.72,.5],[-.31,1.58,.73],.023,t.hub);for(let p of[-1,1]){let b=n([704,249,.48]),F=n([736,299,.54]);b[0]*=p,F[0]*=p,c.rod(b,F,.015,t.frame)}r([[696,396,.85],[699,328,.85],[718,309,.78],[784,305,.79],[813,315,.78],[860,325,.76],[882,341,.65],[947,352,.33],[947,398,.33],[888,379,.64],[862,345,.73],[815,336,.75],[754,334,.75],[712,394,.79]],t.enamel),g([[719,309,.78],[786,304,.78],[813,312,.77],[862,322,.74],[883,337,.65],[947,350,.33]],t.enamel),g([[753,334,.75],[808,337,.74],[852,348,.71],[883,385,.62],[905,400,.49]],t.arch),r([[881,344,.656],[945,355,.34],[946,395,.34],[893,379,.625]],t.frame),r([[889,349,.64],[937,358,.38],[937,386,.378],[900,376,.6]],t.hub);for(let p of[-1,1]){let b=n([910,366,.523]);b[0]*=p,c.rod(b,[b[0]+.005*p,b[1],b[2]+.012],.048,t.hub,24)}g([[948,352,.328],[949,394,.326]],t.vent);for(let p=0;p<14;p++)g([[949,354+p*2.75,.327],[949,354.8+p*2.75,.327]],t.frame);r([[889,378,.64],[947,397,.33],[945,428,.32],[914,487,.326],[880,495,.42],[901,460,.47],[911,434,.54],[899,422,.63]],t.fold),g([[947,397,.33],[944,429,.32],[925,465,.32],[913,488,.326],[881,495,.42]],t.fold),g([[964,411,.18],[964,418,.18]],t.vent);for(let p of[-1,1]){let b=n([956,417,.247]);b[0]*=p,c.box(b,[.046,.091,.015],t.vent,[-.21,0,0]);let F=n([971,450,.13]);F[0]*=p,c.rod(F,[F[0],F[1],F[2]+.01],.012,t.steel,8)}let M=[[725,309,.695],[778,307,.72],[814,315,.711],[878,329,.667],[935,344,.4]];r([M[0],M[1],M[2],M[3],M[4],[937,347,.397],[879,331,.665],[815,317,.7],[779,310,.72]],t.edge,.005);for(let p of[-1,1]){let b=n([914,365,.514]);b[0]*=p;let F=new e.SphereGeometry(.044,24,14);F.scale(.86,.94,.19),F.translate(b[0],b[1],b[2]+.015),c.append(F,t.chrome);let D=new e.SphereGeometry(.026,18,12);D.scale(.72,.85,.2),D.translate(b[0],b[1],b[2]+.022),c.append(D,t.lamp)}let A=[[580,229,.41],[599,215,.39],[631,207,.37],[668,204,.35],[663,227,.4]];r(A,t.frame),g(A,t.frame),g([[668,205,.35],[663,226,.39]],t.vent),r([[583,227,.44],[597,216,.421],[632,208,.403],[666,205,.386],[661,225,.435]],t.hub,.012),r([[582,228,.444],[663,225,.438],[665,228,.432],[581,231,.437]],t.vent,.011);let C=n([669,218,.35]);for(let p=-3;p<=3;p++){let b=p*.084;c.box([b,C[1],C[2]+.012],[.022,.044,.018],t.hub)}for(let p of[-1,1]){let b=V=>[V[0]*p,V[1],V[2]];for(let[V,I,G,j]of[[568,338,.916,.029],[545,405,.913,.027],[719,326,.9,.031],[710,343,.896,.027]]){let B=n([V,I,G]);c.rod(b(B),b([B[0]-.008,B[1],B[2]]),j,t.hub,18);let L=b([B[0]-.01,B[1],B[2]]);c.box(L,[.009,.009,j*.91],t.chrome,[0,0,.04])}for(let[V,I,G,j]of[[568,338,.87,.024],[544,405,.858,.022],[546,433,.77,.015],[720,325,.83,.02],[980,331,.09,.019]]){let B=n([V,I,G]);c.rod(b(B),b([B[0]-.009,B[1],B[2]]),j,t.frame,16)}c.rod(b(n([687,316,.8])),b(n([676,303,.94])),.02,t.frame);let F=b(n([663,300,.98]));c.box(F,[.099,.088,.17],t.frame,[0,p*.1,0]);let D=new e.SphereGeometry(1,26,16);D.scale(.055,.053,.105),D.translate(...F),c.append(D,t.frame),c.rod(b(n([679,317,.86])),b(n([669,307,.97])),.026,t.frame,12);for(let V of[[[-.65,1.59,-1.11],[-.5,1.98,-1.75]],[[-.5,1.98,-1.75],[-.51,1.67,-2.14]],[[-.6,1.61,-2],[-.55,1.92,-1.76]],[[-.69,.73,-1.08],[-.69,.73,1.11]],[[-.61,.74,-1.15],[-.65,1.18,-.78]],[[-.7,.71,.93],[-.64,1.13,.71]]])c.rod(b(V[0]),b(V[1]),.042,t.frame)}let P=[[419,264,.7],[450,260,.71],[483,260,.64],[474,278,.64],[418,282,.7]];r(P,t.hub),g(P,t.frame);for(let p of[-1,1])c.rod([p*.54,1.6,-2.1],[p*.55,1.92,-2.01],.034,t.frame),c.rod([p*.58,1.62,-2.22],[p*.58,1.93,-2.18],.028,t.hub),c.rod([p*.58,1.69,-1.55],[p*.49,2.034,-1.35],.031,t.frame);c.box([0,1.085,-.14],[1.09,.47,1.63],t.arch),c.box([0,.72,-.04],[1.03,.19,2.85],t.underside),c.finish()}function nt(e,t,u){let i=se(e,u),c=-1.17834,n=2.31881,x=21.9361;function r([o,h,z]){let v=(o-640)/1e3,f=(360-h)/1e3,y=.039+v,k=.002+f,w=-1+v*.039,S=(z-x)/w;return[c+y*S,(n+k*S)/.9,z]}let g=o=>[-o[0],o[1],o[2]];function m(o,h){let z=o.map(r);i.slab(z,[.012,-.018,-.012],h),i.slab(z.map(g),[-.012,-.018,-.012],h)}function l(o,h){let z=o.map(r);for(let v=1;v<z.length;v++)i.face([z[v-1],z[v],g(z[v]),g(z[v-1])],h)}function a(o,h,z,v){let f=r(o),y=r(h);i.rod(f,y,z,v),i.rod(g(f),g(y),z,v)}function s(o,h,z){let v=r(o);i.rod(v,g(v),h,z)}i.box([0,.77,-.1],[1.2,.28,2.67],t.frame);for(let o of[-1,1])i.box([o*.3,1.39,-.35],[.42,.65,.2],t.cabin,[.16,0,0]),i.box([o*.3,1.83,-.41],[.25,.25,.17],t.frame),i.rod([o*.34,1.16,-.33],[o*.43,1.84,-.41],.029,t.vent);for(let[o,h]of[[[618,406,.72],[625,386,.31]],[[625,386,.31],[629,383,-.16]],[[629,383,-.16],[630,383,-.73]],[[630,383,-.73],[620,410,-1.1]],[[623,402,-.51],[633,388,-.52]],[[634,386,-.45],[648,404,-.45]]])a(o,h,.035,t.frame);s([629,383,-.16],.033,t.hub),s([630,383,-.73],.033,t.frame),s([627,388,.23],.028,t.frame),m([[619,403,.76],[622,397,.62],[625,398,.61],[623,405,.84]],t.vent),i.box([0,2.14,-.16],[.62,.14,.38],t.enamel),i.box([0,2.12,.042],[.54,.1,.018],t.vent),m([[620,405,.75],[629,403,.72],[637,407,.99],[646,419,1.72],[651,421,1.83],[647,426,1.86],[638,424,1.77],[627,416,1.31],[616,414,.98]],t.enamel),m([[600,410,-.12],[619,405,.75],[616,414,.98],[630,420,1.51],[624,421,1.47],[612,417,1.02],[602,431,.54]],t.enamel),m([[600,411,-.12],[602,431,.54],[605,434,.52],[604,418,.16]],t.fold),m([[614,414,.97],[626,417,1.29],[633,422,1.63],[629,422,1.54],[620,419,1.23]],t.frame),m([[619,415,1.11],[623,416,1.21],[625,418,1.29],[622,417.5,1.22]],t.chrome),l([[627,403,.68],[634,405,.82],[644,416,1.52],[649,420,1.78]],t.steel),l([[646,418,1.65],[650,419,1.82],[646,423,1.91]],t.enamel),l([[645,423,1.88],[645,428,1.88]],t.vent),l([[643,429,1.87],[642,432,1.85]],t.edge),a([640,430,1.78],[641,456,1.86],.035,t.spring),a([644,431,1.82],[646,456,1.88],.048,t.enamel),s([640,430,1.8],.052,t.enamel),s([645,456,1.88],.034,t.hub),i.box([0,.75,1.76],[.25,.36,.17],t.frame),i.box([0,.95,1.78],[.19,.04,.14],t.chrome);for(let[o,h]of[[[621,447,1.29],[643,440,1.45]],[[614,451,1.32],[643,444,1.52]],[[621,447,1.29],[639,453,.64]]])a(o,h,.038,t.steel);a([629,428,1.39],[617,449,1.32],.049,t.chrome);for(let o of[-1,1]){let h=new e.Vector3(...r([629,428,1.39])),z=new e.Vector3(...r([617,449,1.32]));h.x*=o,z.x*=o;let v=z.clone().sub(h),f=new e.Vector3(0,0,1).cross(v).normalize(),y=v.clone().cross(f).normalize(),k=[];for(let w=0;w<100;w++){let S=w/99,M=2*Math.PI*8*S;k.push(h.clone().addScaledVector(v,S).addScaledVector(f,.065*Math.cos(M)).addScaledVector(y,.065*Math.sin(M)))}i.append(new e.TubeGeometry(new e.CatmullRomCurve3(k),100,.012,6,!1),t.chrome)}a([619,406,.7],[610,400,.75],.022,t.hub);let d=r([609.5,400,.75]);for(let o of[-1,1]){let h=new e.SphereGeometry(1,18,12);h.scale(.095,.052,.075),h.translate(o*d[0],d[1],d[2]),i.append(h,t.frame)}l([[617,454,.96],[616,458,1.47],[631,461,1.85],[644,461,1.93]],t.underside),i.finish()}function _e(e,t,u,i){let c=new e.Group,n=new e.Group;c.add(n),i?nt(e,t,n):at(e,t,n,u);let x=[],r=[],g=se(e,n),m=i?1.32:u[6],l=i?1.04:u[7]-.194;for(let a of[-1,1])for(let s of[-1,1]){let d=new e.Group,o=Ue(e,t,a,i);d.position.set(a*l,.65,m*s),d.add(o),c.add(d),x.push({steer:d,tire:o,xSide:a,zSide:s});for(let w of[0,1]){let S=.52+w*.21;for(let M of[-.25,.23]){let A=i?S+.12:S+.33;g.rod([a*.4,A,s*(m+.22)+M],[a*(l-.07),S,s*m],.038,t.steel),g.rod([a*.36,A,s*(m+.22)+M],[a*.45,A,s*(m+.22)+M],.058,t.hub)}}if(g.rod([a*.4,.62,s*m],[a*(l-.12),.65,s*m],.052,t.frame),i)continue;let h=new e.Vector3(a*(s>0?.47:.53),s>0?1.51:1.43,s*(s>0?1.89:1.58)),z=new e.Vector3(a*(l-.16),.51,s*(s>0?1.86:1.42)),v=new e.Group;c.add(v);let f=se(e,v),y=h.distanceTo(z);f.rod([0,0,0],[0,y,0],.035,t.chrome),f.rod([0,y*.36,0],[0,y,0],.053,t.hub);let k=[];for(let w=0;w<=126;w++){let S=w/126*Math.PI*2*9;k.push(new e.Vector3(.079*Math.cos(S),y*(.32+.6*w/126),.079*Math.sin(S)))}f.append(new e.TubeGeometry(new e.CatmullRomCurve3(k),144,.013,8,!1),t.spring),f.finish(),r.push({bottom:z,top:h,shock:v,length:y})}return g.finish(),{root:c,body:n,wheels:x,links:r,W:l,L:m,update(a,s,d,o){n.position.y=o;for(let{steer:h,tire:z,zSide:v}of x)h.rotation.y=v>0?d:0,z.rotation.x=s/.65;for(let{bottom:h,top:z,shock:v,length:f}of r){let y=z.clone().sub(h);y.y+=o,v.position.copy(h),v.scale.y=y.length()/f,v.quaternion.setFromUnitVectors(new e.Vector3(0,1,0),y.normalize())}}}}function Oe(e,t,u,i){let c=i?[86,31,196]:[78,39,172],n=i?[6.8,2.65,23.5]:[5.8,3,16],x=i?[-3.4,-.02,-1.4]:[-2.9,.027,-12.8],[r,g,m]=c,l=r*g*m,a=new Float32Array(l),s=new Float32Array(l),d=new Uint8Array(l*2),o=new e.Data3DTexture(d,r,g,m);o.format=e.RGFormat,o.minFilter=o.magFilter=e.LinearFilter,o.unpackAlignment=1,o.needsUpdate=!0;let h=48,z=new Uint8Array(h**3),v=347;for(let S=0;S<z.length;S++)v=Math.imul(v,1664525)+1013904223>>>0,z[S]=v>>>24;let f=new e.Data3DTexture(z,h,h,h);f.format=e.RedFormat,f.minFilter=f.magFilter=e.LinearFilter,f.wrapS=f.wrapT=f.wrapR=e.RepeatWrapping,f.unpackAlignment=1,f.needsUpdate=!0,Object.assign(u,{smokeField:{value:o},flowField:{value:f},volOrigin:{value:new e.Vector3},volSize:{value:new e.Vector3(...n)},viewDepth:{value:null},viewSize:{value:new e.Vector2(1280,720)},clipRange:{value:new e.Vector2(.085,3500)},cameraDir:{value:new e.Vector3}});let y=new e.ShaderMaterial({transparent:!0,side:e.BackSide,depthTest:!1,depthWrite:!1,uniforms:u,vertexShader:"varying vec3 wp;void main(){wp=(modelMatrix*vec4(position,1)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(wp,1);}",fragmentShader:`varying vec3 wp;uniform highp sampler3D smokeField,flowField;
 uniform sampler2D viewDepth;uniform vec2 viewSize,clipRange;
 uniform vec3 volOrigin,volSize,cameraDir;uniform float phase,chase,lightAngle;uniform int mode;
 float noise3(vec3 q){return texture(flowField,q/48.).r;}
 float curl(vec3 p){
   vec3 warp=vec3(noise3(p*.91),noise3(p*.91+17.),noise3(p*.91-9.));
   p+=warp*1.65;
   return noise3(p)*.51+noise3(p*2.17)*.29+noise3(p*4.66)*.14+noise3(p*9.0)*.06;
 }
 void main(){
   vec3 rd=normalize(wp-cameraPosition);
   vec3 inv=1./(rd+vec3(.000001));vec3 a=(volOrigin-cameraPosition)*inv,b=(volOrigin+volSize-cameraPosition)*inv;
   vec3 lo=min(a,b),hi=max(a,b);float start=max(0.,max(max(lo.x,lo.y),lo.z)),stop=min(min(hi.x,hi.y),hi.z);
   float depth=texture2D(viewDepth,gl_FragCoord.xy/viewSize).r;
   float eyeDist=clipRange.x*clipRange.y/(clipRange.y-depth*(clipRange.y-clipRange.x));
   stop=min(stop,eyeDist/max(.01,dot(rd,cameraDir)));
   if(stop<=start)discard;
   float stride=max(.052,(stop-start)/85.);float carry=1.;vec3 outputColor=vec3(0.);
   vec3 sun=normalize(chase>.5?vec3(.15,.24,-.96):vec3(-.44,.74,-.51));
   sun=vec3(sun.x*cos(lightAngle)+sun.z*sin(lightAngle),sun.y,-sun.x*sin(lightAngle)+sun.z*cos(lightAngle));
   float t=start+stride*.39;
   for(int i=0;i<86;i++){
     if(t>=stop||carry<.015)break;
     vec3 P=cameraPosition+rd*t;vec3 uv=(P-volOrigin)/volSize;
     vec2 field=texture(smokeField,uv).rg;
     if(field.r>.013){
       vec3 advection=vec3(phase*.22,phase*.56,phase*(chase>.5?.30:-.54));
       vec3 q=(P-advection)*7.7;
       float n=curl(q);
       float base=field.r*2.8;
       float den=max(0.,base*(.31+1.66*smoothstep(.31,.72,n))-(.79-n)*1.01);
       if(den>.008){
         float aerial=clamp(field.g,0.,1.);
         float shadow=texture(smokeField,uv+sun*.18/volSize).r*.66+
            texture(smokeField,uv+sun*.43/volSize).r*.63+
            texture(smokeField,uv+sun*.85/volSize).r*.53;
         float direct=exp(-shadow*(chase>.5?2.12:2.0));
         float lit=clamp(.18+direct*(.38+.68*n)+(n-curl(q+sun*.61))*.95,0.,1.);
         vec3 low=chase>.5?vec3(.48,.15,.026):vec3(.67,.13,.009);
         vec3 high=chase>.5?vec3(1.,.60,.265):vec3(1.,.59,.25);
         vec3 code=mix(low,high,pow(lit,.70));
         code=mix(code,chase>.5?vec3(.87,.81,.77):vec3(.87,.82,.79),aerial);
         if(mode==1)code=vec3(.34+.43*lit);
         if(mode==2)code=vec3(.60,.39,.18);
         if(mode==3)code=vec3(.85,.57,.14);
         float alpha=1.-exp(-den*stride*(4.15-aerial*1.35));
         outputColor+=code*carry*alpha;carry*=1.-alpha;
       }
     }
     t+=stride;
   }
   float alpha=1.-carry;if(alpha<.003)discard;
   gl_FragColor=vec4(outputColor/alpha,alpha);
 }`}),k=new e.Mesh(new e.BoxGeometry(...n),y);k.name="Entrained oxide and salt volume",k.renderOrder=17,k.frustumCulled=!1,t.add(k);function w(S,M){a.fill(0),s.fill(0);let A=[M.x+x[0],x[1],M.z+x[2]];u.volOrigin.value.fromArray(A),k.position.set(...A).addScaledVector(u.volSize.value,.5);let C=i?.77:.68;for(let P of S){if(P.info[1]<.01)continue;let p=(P.c[0]-A[0])*r/n[0],b=(P.c[1]-A[1])*g/n[1],F=(P.c[2]-A[2])*m/n[2],D=Math.max(1.05,P.r[0]*r/n[0]*1.27),V=Math.max(1,P.r[1]*g/n[1]*1.23),I=Math.max(1.1,P.r[2]*m/n[2]*1.29),G=Math.max(0,Math.floor(p-D)),j=Math.min(r-1,Math.ceil(p+D)),B=Math.max(0,Math.floor(b-V)),L=Math.min(g-1,Math.ceil(b+V)),q=Math.max(0,Math.floor(F-I)),J=Math.min(m-1,Math.ceil(F+I));for(let Y=q;Y<=J;Y++)for(let W=B;W<=L;W++){let O=((Y+.5-F)/I)**2+((W+.5-b)/V)**2;if(!(O>1))for(let Z=G;Z<=j;Z++){let X=1-O-((Z+.5-p)/D)**2;if(X<=0)continue;let T=Z+r*(W+g*Y),_=X*X*P.info[1]*C;a[T]+=_,s[T]+=_*P.info[3]}}}for(let P=0;P<l;P++)d[2*P]=Math.min(255,Math.round(255*(1-Math.exp(-a[P])))),d[2*P+1]=a[P]>1e-4?Math.min(255,255*s[P]/a[P]):0;o.needsUpdate=!0}return{update:w,dispose(){o.dispose(),f.dispose()}}}var $=e=>{let t=Math.sin(e*127.1+311.7)*43758.5453;return t-Math.floor(t)},ve=e=>$(e)*2-1;function We(e,t,u,i,c,n,x,r){let m=Oe(e,t,i,u),l={};for(let[k,w]of[["center",3],["radii",3],["dustInfo",4]]){let S=new e.InstancedBufferAttribute(new Float32Array(1200*w),w);S.setUsage(e.DynamicDrawUsage),l[k]=S}let a=new e.InstancedBufferGeometry().copy(new e.PlaneGeometry(2,2));for(let k of["center","radii","dustInfo"])a.setAttribute(k,l[k]);let s=new e.Mesh(a,new e.ShaderMaterial({uniforms:i,transparent:!0,depthWrite:!1,side:e.DoubleSide,vertexShader:`attribute vec3 center,radii;attribute vec4 dustInfo;varying vec2 local;
    varying float shade;uniform float lightAngle;
    void main(){local=position.xy;shade=dustInfo.y*(1.-dustInfo.w*.75)*.105;
    vec3 P=vec3(center.x+(local.x*radii.x)-center.y*.64*cos(lightAngle),.061,center.z+local.y*radii.z+center.y*.21);
    gl_Position=projectionMatrix*viewMatrix*vec4(P,1);}`,fragmentShader:`varying vec2 local;varying float shade;uniform int mode;void main(){if(mode!=0)discard;
      float a=max(0.,1.-dot(local,local));gl_FragColor=vec4(.21,.19,.20,a*a*shade);}`}));s.frustumCulled=!1,s.renderOrder=9,t.add(s);let d=new e.InstancedMesh(new e.IcosahedronGeometry(1,0),new e.MeshStandardMaterial({color:16777215,roughness:.88}),1100);d.name="Ballistic sand and salt chips",d.frustumCulled=!1,t.add(d);let o=new e.Object3D,h=new e.Color;function z(k,w){let S=r.curves[w>0?1:0],M=Math.max(0,Math.min(S.length-2,Math.floor((k-S[0][0])*16))),A=S[M],C=S[M+1],P=Math.max(0,Math.min(1,(k-A[0])/(C[0]-A[0])));return[1,2,3].map(p=>A[p]+P*(C[p]-A[p]))}let v=[];function f(k){v=[];let w=u?30:38;for(let M of[-1,1])for(let A of[-1,1]){if(u&&M<0)continue;let C=u?4.05:2.75;for(let P=Math.floor((k-C)*w);P<=Math.floor(k*w);P++){let p=P+401+(A+1)*929+(M+1)*337,b=k-(P+$(p)*.68)/w;if(b<0||b>C)continue;let F=c(k-b),D=Math.cos(F.yaw),V=Math.sin(F.yaw),I=A*n,G=M*x,j=$(p+1),B=$(p+5),L=1-Math.exp(-b*1.32),q=Math.max(0,1-b/C),Y=.17+.83*Math.max(0,Math.sin(P*(u?.29:.36)+A*4.1+1.6*Math.sin(P*.081+M)))**1.3,W=I+A*L*((u?.68:.51)+.31*j)+ve(p+6)*L*.25,O=G+(u?1:-1)*L*((u?3.6:4.8)+B*1.8)+ve(p+11)*L*.36,Z=$(p+9),X=Z>(u?.78:.8),T=(u?.07:.056)+(u?.165:.091)*b*(.9+.42*B),_=(u?.017:.062)+L*(u?.15:.06)+Y*Math.max(0,Math.sin(b*3.2))*(u?.24:.14);X&&(T*=2.3,_+=L*(u?.33:.5)+b*(u?.07:.17));let H=u?1:1.12,N=[(.088+(.17+j*.12)*b)*H,T*H,(.11+(.21+B*.13)*b)*H];X&&(N[0]*=1.65,N[2]*=1.6);let R=F.x+D*W+V*O,U=F.z-V*W+D*O,re=(X?.31:1.95)*(u?M===1?1:.37:M===1?1:.75)*q**(u?.93:1.1)*(.17+1.57*Y)*Math.min(1,b*27);if(u){let[ee,ie,K]=z(k-b,A),E=Math.max(.03,ee*5.6);W=I+ie*L*1.27+ve(p+10)*L*.22,O=G+r.drift*L+ve(p+27)*.17*L,R=F.x+D*W+V*O,U=F.z-V*W+D*O,_=.024+Math.min(1,b*5)*(.083+.055*B)*Math.min(1.65,E)+(X?.084*b:0),N[0]=(.075+K*1.15*L)*(X?1.85:1)*(.78+.27*B),N[1]=(.08+(.085+.064*j)*L*(.63+Math.min(1.65,E)))*(X?2.2:1),N[2]=(.12+(.16+.13*j)*L)*(X?1.75:1),re=(X?.22:1.8)*E**1.34*(.38+Y*.89)*Math.min(1,b*24)}v.push({c:[R,_,U],r:N,info:[j*32,re,b,X?.87+.12*B:u?.1+.38*b/C:.035+.34*b/C]})}}if(!u)for(let M of[-1,1])for(let A=Math.floor((k-4.2)*10);A<=Math.floor(k*10);A++){let C=k-(A+.5)/10;if(C<0)continue;let P=A+4527+M*71,p=1-Math.exp(-C*.86),b=c(k-C),F=2.45+1.25*$(P),D=Math.cos(b.yaw),V=Math.sin(b.yaw),I=M*(n+.45*p)+Math.sin(A*.61)*.33*C,G=-x-F*p-C*.28,j=.1+C*(.47+.35*$(P+2))+.21*Math.sin(C*2.1),B=[.2+C*.26,.23+C*.32,.28+C*.44],L=[b.x+D*I+V*G,j,b.z-V*I+D*G],q=.18*p*(1-C/4.2)*(.3+.7*(.5+.5*Math.sin(A*.31+M*.54))**2);v.push({c:L,r:B,info:[$(P)*32,q,C,.94]})}m.update(v,c(k));let S=0;for(let M of[-1,1])for(let A of u?[1]:[-1,1]){let C=u?98:84;for(let P=Math.floor((k-(u?2.3:1.5))*C);P<=Math.floor(k*C);P++){let p=P+3061+(M+1)*935+(A+1)*354,b=k-(P+$(p)*.84)/C;if(b<0)continue;let F=.5+$(p+21)**2*(u?3.4:2.6),D=F*2/9.81,V=Math.min(b,D),I=c(k-b),G=M*(n+V*(.24+1.33*$(p+2)))+ve(p+34)*V*.6,j=A*x+(u?1:-1)*V*(.6+$(p+4)*3.7),B=Math.cos(I.yaw),L=Math.sin(I.yaw),q=.0035+$(p+6)**4*.017;o.position.set(I.x+B*G+L*j,(u?.007:.062)+q*.4+F*V-4.905*V*V,I.z-L*G+B*j),o.scale.set(q*.9,q*(.6+.31*$(p+7)),q*1.4),o.rotation.set(V*5,p*.81,b*3),o.updateMatrix(),d.setMatrixAt(S,o.matrix),h.setRGB(.12+.4*$(p+7),.041+.14*$(p+7),.014+.065*$(p+7)),d.setColorAt(S++,h)}}d.count=S,d.instanceMatrix.needsUpdate=!0,d.instanceColor&&(d.instanceColor.needsUpdate=!0)}function y(k){let w=new e.Vector3;k.getWorldDirection(w);for(let S of v)S.depth=S.c[0]*w.x+S.c[1]*w.y+S.c[2]*w.z;v.sort((S,M)=>M.depth-S.depth);for(let S=0;S<v.length;S++){let M=v[S];l.center.setXYZ(S,...M.c),l.radii.setXYZ(S,...M.r),l.dustInfo.setXYZW(S,...M.info)}for(let S of Object.values(l))S.needsUpdate=!0;a.instanceCount=v.length}return{update:f,sort:y,dispose:m.dispose}}function Ae(e,t,u=!1){let i=e.findIndex(g=>g[0]>=t);if(i<0&&(i=e.length-1),i===0&&!u)return e[0].slice(1);i=Math.max(i,1);let c=e[i-1],n=e[i],x=(t-c[0])/(n[0]-c[0]),r=u?x:Math.max(0,Math.min(1,x));return c.slice(1).map((g,m)=>g+(n[m+1]-g)*r)}function st(e,t,u,i,c,n){let x=c.filter(o=>o[0]===i),r=x.length+180,g=new e.IcosahedronGeometry(1,1),m=new e.MeshStandardMaterial({color:16777215,roughness:.97});m.name="salt crystal";let l=new e.InstancedMesh(g,m,r),a=o=>{let h=Math.sin(o*28.014)*12741.716;return h-Math.floor(h)},s=new e.Object3D,d=new e.Color;for(let o=0;o<r;o++){let h=x[o],z=h?h[1]:(a(o+4)-.5)*(i?38:25),v=h?h[2]:(a(o+104)-.5)*(i?90:31),f=h?h[3]:.002+Math.pow(a(o+143),16)*.033;s.position.set(z,-f*.09,v),s.scale.set(f,h?Math.min(h[4]*1.15,f):f*.65,f*(.82+.27*a(o+77))),s.rotation.set(.22*a(o+87),a(o+13)*6,.22*a(o+32)),s.updateMatrix(),l.setMatrixAt(o,s.matrix),h?d.setRGB(h[5],h[6],h[7],e.SRGBColorSpace):d.setScalar(.22+.7*a(o+280)),l.setColorAt(o,d)}return l.name="crystals",t.add(l),l}function it(e,t){let c=new Uint8Array(64800),n=t?[[.18,.25,.34],[.66,.47,.36],[.56,.52,.47]]:[[.37,.55,.65],[.85,.82,.77],[.61,.55,.47]];for(let r=0;r<90;r++)for(let g=0;g<180;g++){let m=r/89,l=m<.5?0:1,a=m<.5?m*2:(m-.5)*2,s=(r*180+g)*4;for(let d=0;d<3;d++)c[s+d]=255*(n[l][d]*(1-a)+n[l+1][d]*a);c[s+3]=255}let x=new e.DataTexture(c,180,90);return x.mapping=e.EquirectangularReflectionMapping,x.colorSpace=e.SRGBColorSpace,x.needsUpdate=!0,x}async function Me({THREE:e,renderer:t,assetURL:u},i){let c="data/salt-circuit/rally/",[n,x,r,g,m,l,a,s]=await Promise.all(["camera.json","storm.bin",(i?"pursuit":"rover")+"-visibility.bin","clasts.json","crust.png",(i?"pursuit":"rover")+"-finish.png","emission.json","strata.bin"].map(async N=>{let R=await fetch(u(c+N));if(!R.ok)throw Error("Rally "+N+" "+R.status);return N.endsWith("json")?R.json():N.endsWith(".png")?createImageBitmap(await R.blob(),{colorSpaceConversion:"none"}):R.arrayBuffer()})),d=new e.DataTexture(new Uint8Array(x),512,145,e.RGFormat,e.UnsignedByteType);d.magFilter=d.minFilter=e.LinearFilter,d.needsUpdate=!0,d.unpackAlignment=1;let o=new e.Scene,h=new e.PerspectiveCamera(34,16/9,.085,3500),z=new e.Vector3,v=new e.Vector3(0,1,0),f=new e.WebGLRenderTarget(768,768,{depthTexture:new e.DepthTexture(768,768)}),y=new e.OrthographicCamera(-4.7,4.7,4.7,-4.7,.1,26);y.layers.set(1);let k=new e.MeshBasicMaterial({color:0,side:e.DoubleSide}),w={cloudDepth:{value:d},lightAngle:{value:0},phase:{value:0},chase:{value:i?1:0},mode:{value:0},shadowMatrix:{value:new e.Matrix4},tireShadow:{value:f.depthTexture}},S=new e.Data3DTexture(new Uint8Array(r),79,60,137);S.format=e.RGFormat,S.type=e.UnsignedByteType,S.minFilter=S.magFilter=e.LinearFilter,S.unpackAlignment=1,S.needsUpdate=!0,w.visibilityField={value:S},w.toRig={value:new e.Matrix4};let M=new e.Texture(m);M.wrapS=M.wrapT=e.RepeatWrapping,M.anisotropy=Math.min(8,t.capabilities.getMaxAnisotropy()),M.needsUpdate=!0,w.crust={value:M};let A=new e.Texture(l);A.flipY=!1,A.minFilter=A.magFilter=e.LinearFilter,A.generateMipmaps=!1,A.needsUpdate=!0,w.coatCorrection={value:A};let C=Le(e);Re(e,C,w,i);let P=_e(e,C,n.base,i);if(o.add(P.root),i){P.body.scale.y=.9;for(let{tire:N,steer:R,xSide:U}of P.wheels)N.scale.set(1,.71,.71),R.position.y=.46,R.position.x=U*1.15}let p=[];P.root.traverse(N=>{N.isMesh&&(N.layers.enable(1),p.push([N,N.material]))});let b=st(e,o,C,i,g,w);p.push([b,b.material]);let F=new Map,D=new e.MeshStandardMaterial({color:11907239,roughness:.83,side:e.DoubleSide}),V=new e.MeshBasicMaterial({color:9816506,wireframe:!0}),I=new e.MeshBasicMaterial({color:197379,side:e.DoubleSide});function G(N){if(!F.has(N)){let R=Object.values(C).indexOf(N)+1,U=new e.Color().setHSL((R*.141+.07)%1,.65,.48);F.set(N,new e.MeshBasicMaterial({color:U,side:e.DoubleSide}))}return F.get(N)}let j=new e.DirectionalLight(16774373,i?2:2.75),B=new e.HemisphereLight(i?13751786:14480127,i?11048845:14268324,i?1.6:1.41);o.add(j,j.target,B),o.environment=it(e,i),o.environmentIntensity=i?.51:.72,Ne(e,o,i,n,w,new Uint8Array(s)),qe(e,o,w);function L(N){if(i)return{x:0,z:-N*a.speed,yaw:.014*Math.sin(N*.85)};let R=Ae(n.road,253+N*24,!0);return{x:R[0],z:R[1],yaw:R[2]}}let q=We(e,o,i,w,L,i?1.15:P.W,P.L,a),J=new e.WebGLRenderTarget(768,432,{depthTexture:new e.DepthTexture(768,432)}),Y=new e.Vector2;o.traverse(N=>{N.isMesh&&(N.layers.test(y.layers)||N.name==="Cut salt crust"||N.name==="Evaporite floor"||N.name==="crystals")&&N.layers.enable(2)});let W,O=!0,Z,X;function T({frame:N,localFrame:R,light:U=0,pass:oe="final"}){let re=i?339:253,ee=R??N-re,ie=ee%3===1?ee-1:ee,K=ie/24,E=re+ie,Q=L(K),ce=E!==Z;P.root.position.set(Q.x,0,Q.z),P.root.rotation.y=Q.yaw,P.root.updateMatrixWorld(!0),w.toRig.value.copy(P.root.matrixWorld).invert();let pe=.007*Math.sin(K*12.8+.5)+.005*Math.sin(K*20.4);if(P.update(K,Q.z,i?.018*Math.sin(K*2):.035*Math.sin(K*1.6),pe),z.set(Q.x,i?.92:1.1,Q.z),i){let[le,ae,ge]=Ae(n.pursuit,E),de=1e3,ne=de*2.73/ge+P.L,xe=1.96+(ae-362)*ne/de,fe=-(le-601)*ne/de;h.position.set(fe,xe,Q.z+ne),h.lookAt(fe+.039,xe+.002,Q.z+ne-1),h.fov=e.MathUtils.radToDeg(2*Math.atan(360/de))}else{let[le,ae,ge,de,ne,xe]=Ae(n.poses,E),fe=Math.sin(le),Se=Math.cos(le),$e=new e.Vector3(-fe*ae+Se*ge,de,Se*ae+fe*ge);h.position.copy($e.applyAxisAngle(v,Q.yaw)).add(P.root.position);let Ze=new e.Vector3(fe*Math.cos(ne),-Math.sin(ne),-Se*Math.cos(ne)).applyAxisAngle(v,Q.yaw);h.lookAt(Ze.add(h.position)),h.fov=e.MathUtils.radToDeg(2*Math.atan(360/xe))}h.updateProjectionMatrix(),h.updateMatrixWorld(!0);let te=i?new e.Vector3(2.1,4.35,-4.9):new e.Vector3(-4.2,7,-2.6);if(te.applyAxisAngle(v,U),j.position.copy(z).add(te),j.target.position.copy(z),y.position.copy(z).add(te.normalize().multiplyScalar(12)),y.lookAt(z),y.updateMatrixWorld(!0),w.shadowMatrix.value.multiplyMatrices(y.projectionMatrix,y.matrixWorldInverse),w.phase.value=K,w.lightAngle.value=U,ce&&q.update(K),oe!==W){w.mode.value=["final","clay","mesh","ids","effects"].indexOf(oe);for(let[le,ae]of p)le.material={final:ae,clay:D,mesh:V,ids:G(ae),effects:I}[oe]||ae;W=oe}O=O||ce||U!==X,X=U,Z=E}function _(){if(O){let oe=t.getRenderTarget(),re=t.autoClear,ee=o.overrideMaterial;o.overrideMaterial=k,t.autoClear=!0,t.setRenderTarget(f),t.clear(),t.render(o,y),t.setRenderTarget(oe),o.overrideMaterial=ee,t.autoClear=re,O=!1}q.sort(h);let N=t.getRenderTarget(),R=o.overrideMaterial,U=h.layers.mask;w.viewDepth.value=J.depthTexture,h.getWorldDirection(w.cameraDir.value),t.getDrawingBufferSize(Y),w.viewSize.value.copy(Y),h.layers.set(2),o.overrideMaterial=k,t.setRenderTarget(J),t.clear(),t.render(o,h),t.setRenderTarget(N),h.layers.mask=U,o.overrideMaterial=R,t.render(o,h)}function H(){let N=new Set,R=new Set([...Object.values(C),D,V,I,...F.values(),k]);o.traverse(U=>{U.geometry&&N.add(U.geometry),U.material&&R.add(U.material)});for(let U of N)U.dispose();for(let U of R)U.dispose();o.environment.dispose(),f.dispose(),J.dispose(),q.dispose(),d.dispose(),S.dispose(),M.dispose(),m.close(),A.dispose(),l.close()}return{scene:o,camera:h,orbitTarget:z,update:T,render:_,dispose:H}}async function Xe(e){return Me(e,!1)}async function Ye(e){return Me(e,!0)}async function eo(e){let{renderer:t,THREE:u}=e,i=new u.Vector4,c=new u.Vector4,n=new u.Color,x=new u.Vector4,r=new u.Color,g=await Promise.allSettled([Ce,je,Ge,Ie,Xe,Ye].map(async s=>{let d=await s(e);try{return await d.ready,d}catch(o){throw d.dispose(),o}})),m=g.filter(s=>s.status==="fulfilled").map(s=>s.value),l=g.find(s=>s.status==="rejected");if(l){for(let s of m)s.dispose();throw l.reason}let a=m[0];return{get camera(){return a.camera},get scene(){return a.scene},get orbitTarget(){return a.orbitTarget},update(s){if(!m[s.shot])throw new RangeError("Unknown Salt Circuit shot "+s.shot);a=m[s.shot],a.update(s)},render(s){if(!a.render){t.render(a.scene,a.camera);return}let d=t.getRenderTarget(),o=t.getActiveCubeFace(),h=t.getActiveMipmapLevel();t.getViewport(i),t.getScissor(c),t.getClearColor(n);let z=t.getScissorTest(),v=t.getClearAlpha(),f=t.autoClear,y=t.xr.enabled,k=t.shadowMap.autoUpdate;try{a.render(s)}finally{(t.getRenderTarget()!==d||t.getActiveCubeFace()!==o||t.getActiveMipmapLevel()!==h)&&t.setRenderTarget(d,o,h),t.getViewport(x).equals(i)||t.setViewport(i),t.getScissor(x).equals(c)||t.setScissor(c),t.getScissorTest()!==z&&t.setScissorTest(z),(t.getClearAlpha()!==v||!t.getClearColor(r).equals(n))&&t.setClearColor(n,v),t.autoClear=f,t.xr.enabled=y,t.shadowMap.autoUpdate=k}},dispose(){for(let s of m)s.dispose()}}}export{eo as createFilm};
