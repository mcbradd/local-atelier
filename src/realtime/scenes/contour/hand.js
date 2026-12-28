/** Closed palm and independent articulated phalanges. Coordinates are fitted
 * native-pixel joint centers, with relative depth in the camera's metric gauge. */
const handPoses = [
  [80,
    [[176,404,-50],[129,325,-61],[181,232,-94],[218,158,-114]],
    [[326,319,-109],[451,234,-145],[535,157,-178],[610,91,-202]],
    [[423,339,-105],[555,250,-135],[644,150,-170],[711,83,-199]],
    [[520,365,-95],[630,270,-122],[707,181,-155],[770,131,-173]],
    [[604,405,-80],[691,325,-105],[747,256,-133],[787,217,-144]]],
  [100,
    [[172,392,-45],[131,303,-50],[193,215,-68],[257,129,-94]],
    [[324,310,-105],[440,200,-123],[532,108,-145],[592,47,-167]],
    [[428,334,-100],[548,222,-115],[615,105,-135],[685,36,-152]],
    [[525,360,-93],[619,257,-104],[673,147,-121],[742,77,-130]],
    [[601,401,-76],[675,310,-87],[721,227,-99],[772,174,-110]]],
  [110,
    [[178,392,-42],[152,288,-43],[230,192,-59],[311,101,-68]],
    [[327,311,-104],[426,187,-111],[515,84,-112],[586,8,-105]],
    [[424,340,-94],[537,218,-98],[598,90,-91],[669,10,-77]],
    [[522,364,-84],[609,254,-86],[647,133,-69],[711,48,-43]],
    [[601,402,-71],[671,305,-65],[696,207,-44],[731,136,-16]]],
  [120,
    [[191,389,-39],[177,270,-27],[268,179,-33],[383,113,-20]],
    [[335,304,-98],[424,174,-91],[494,69,-60],[545,9,-34]],
    [[433,330,-90],[527,200,-65],[547,92,-24],[594,31,12]],
    [[513,350,-83],[605,233,-37],[612,127,1],[653,63,40]],
    [[586,396,-70],[651,283,-17],[647,191,28],[669,134,63]]],
  [126,
    [[194,385,-37],[183,258,-16],[278,169,-9],[397,111,10]],
    [[338,298,-96],[431,164,-76],[471,68,-27],[521,14,13]],
    [[428,321,-85],[520,188,-46],[518,99,16],[522,92,75]],
    [[507,347,-78],[585,225,-20],[582,145,42],[566,132,97]],
    [[579,387,-65],[636,276,6],[621,210,72],[596,208,120]]],
  [135,
    [[201,386,-34],[183,251,-7],[288,152,6],[465,87,33]],
    [[338,292,-95],[428,153,-55],[482,71,8],[470,106,89]],
    [[422,315,-82],[541,198,-21],[541,182,48],[449,221,129]],
    [[497,347,-71],[610,263,12],[542,257,82],[452,286,161]],
    [[566,384,-59],[619,336,24],[561,329,95],[486,358,170]]],
  [140,
    [[206,384,-31],[194,246,3],[298,139,11],[437,77,42]],
    [[342,290,-94],[423,131,-49],[468,101,26],[430,127,106]],
    [[427,314,-79],[548,199,-8],[516,201,61],[411,259,143]],
    [[492,343,-69],[603,275,23],[501,298,91],[390,373,168]],
    [[558,387,-58],[614,351,34],[535,385,98],[435,445,171]]],
  [150,
    [[205,386,-31],[210,251,2],[318,134,17],[456,87,40]],
    [[347,295,-94],[422,136,-44],[461,131,32],[389,179,103]],
    [[436,321,-78],[559,213,-3],[494,217,70],[404,297,148]],
    [[504,348,-68],[605,301,25],[482,343,96],[394,435,171]],
    [[568,392,-57],[626,377,36],[529,426,104],[430,513,168]]],
  [159,
    [[203,388,-32],[217,257,5],[319,151,18],[461,104,36]],
    [[353,302,-94],[429,152,-43],[470,146,28],[369,215,113]],
    [[439,329,-75],[557,203,-5],[523,214,70],[421,292,158]],
    [[507,354,-66],[612,295,22],[515,327,94],[399,435,177]],
    [[574,398,-55],[632,379,36],[540,438,102],[447,520,174]]]
]
const widths=[[78,64,48,37],[62,48,41,33],[61,48,40,33],[53,43,37,32],[48,38,33,29]]
export function skinHand(ctx,parent,skin,grain) {
  const {T,add,at}=ctx
  const material=new T.MeshStandardMaterial({map:skin,roughness:.78,side:T.DoubleSide})
  const nailMat=new T.MeshPhysicalMaterial({color:0xb17b69,roughness:.39,clearcoat:.17})
  const calc=(p,z)=>at(p.x,p.y,z)
  const project=p=>new T.Vector2((456+p.x/(1-p.z/1450))/912,(304-p.y/(1-p.z/1450))/608)
  const rest=handPoses[0],side=new T.Vector3(),normal=new T.Vector3(),lever=new T.Vector3()
  const columns=32,rows=31,tau=2*Math.PI
  const fingers=[]
  function grid(rings,sides){
    const g=new T.BufferGeometry(),p=new T.Float32BufferAttribute(new Float32Array((rings+1)*(sides+1)*3),3),uv=new T.Float32BufferAttribute(new Float32Array((rings+1)*(sides+1)*2),2)
    g.setAttribute('position',p);g.setAttribute('uv',uv)
    const idx=[]
    for(let i=0;i<rings;i++)for(let j=0;j<sides;j++){
      const k=i*(sides+1)+j,b=k+sides+1
      idx.push(k,k+1,b,k+1,b+1,b)
    }
    g.setIndex(idx);return g
  }
  const palm=grid(34,64),palmMesh=add(parent,'thenar, palm and wrist',palm,material)
  palmMesh.frustumCulled=false
  for(let f=0;f<5;f++){
    const geometry=grid(rows,columns)
    const mesh=add(parent,['thumb','index finger','middle finger','ring finger','little finger'][f],geometry,material)
    mesh.frustumCulled=false
    const nail=add(parent,'nail '+f,new T.SphereGeometry(1,24,14),nailMat)
    fingers.push({geometry,nail})
  }
  const restKnots=[[-122,831,190,513],[55,553,133,650],[57,432,100,685],[52,353,60,690],[87,293,35,623],[222,300,7,575],[321,321,0,479]]
  const closedKnots=[[-72,848,190,612],[114,550,130,683],[126,430,94,686],[137,336,62,673],[151,286,35,636],[210,231,12,607],[335,181,0,525]]
  function buildPalm(alpha,bake){
    const verts=palm.attributes.position,uv=palm.attributes.uv
    for(let i=0;i<=34;i++){
      const u=i/34,k=Math.min(5,Math.floor(u*6)),v=u*6-k
      const val=n=>(restKnots[k][n]*(1-v)+restKnots[k+1][n]*v)*(1-alpha)+(closedKnots[k][n]*(1-v)+closedKnots[k+1][n]*v)*alpha
      const l=val(0),r=val(3),y=val(1),rad=(r-l)/2
      for(let j=0;j<=64;j++){
        const a=j/64*tau,dx=Math.cos(a),front=Math.sin(a),x=l+rad*(1+dx)
        const yy=y+(u**2.7)*64*(1+dx)+16*Math.sin(u*Math.PI)*dx
        const z=-112+(yy-320)*.31+(front>0?85:77)*front*(1-.64*u**6)+34*Math.max(0,-dx)*Math.max(0,front)
        const vec=at(x,yy,z),ix=i*65+j
        verts.setXYZ(ix,vec.x,vec.y,vec.z)
        if(bake){const tex=project(vec);uv.setXY(ix,tex.x,tex.y)}
      }
    }
    // Collapse the unexposed wrist and knuckle ends to close their volume.
    for(const index of [0,34]){
      const centre=new T.Vector3()
      for(let j=0;j<64;j++)centre.add(new T.Vector3().fromBufferAttribute(verts,index*65+j))
      centre.divideScalar(64)
      for(let j=0;j<=64;j++)verts.setXYZ(index*65+j,centre.x,centre.y,centre.z)
    }
    verts.needsUpdate=true;palm.computeVertexNormals()
  }
  function update(frame,bake=false){
    let b=handPoses.findIndex(row=>row[0]>=frame)
    if(b<0)b=handPoses.length-1
    const a=Math.max(0,b-1),lo=handPoses[a],hi=handPoses[b],mix=a===b?0:(frame-lo[0])/(hi[0]-lo[0])
    buildPalm(Math.min(1,Math.max(0,(frame-80)/66)),bake)
    for(let f=0;f<5;f++){
      const points=lo[f+1].map((p,i)=>p.map((v,j)=>v+(hi[f+1][i][j]-v)*mix))
      const w=widths[f]
      const knots=points.map(([x,y,z])=>at(x,y,z))
      const curve=new T.CatmullRomCurve3(knots,false,'centripetal')
      // Transport a nearly transverse anatomical axis across the curl. This
      // naturally turns the dorsal nail towards camera as a joint flexes.
      const baseDirection=knots[1].clone().sub(knots[0]).normalize()
      const transverse=new T.Vector3(baseDirection.y,-baseDirection.x,0).normalize()
      const {geometry,nail}=fingers[f],pos=geometry.attributes.position,uv=geometry.attributes.uv
      for(let i=0;i<=rows;i++){
        const t=i/rows,center=curve.getPoint(t),tan=curve.getTangent(t).normalize()
        side.copy(transverse).addScaledVector(tan,-tan.dot(transverse)).normalize()
        normal.crossVectors(side,tan).normalize()
        const j0=Math.min(2,Math.floor(t*3)),blend=t*3-j0
        let r=w[j0]*(1-blend)+w[j0+1]*blend
        if(t>.853)r*=Math.sqrt(Math.max(.0001,1-((t-.853)/.147)**2))
        if(t<.06)r*=Math.sin(t/.06*Math.PI/2)
        r*=1+(f===0?.08:.25)*Math.max(0,(frame-110)/49);const knuckle=1+.039*Math.cos(6*Math.PI*t)
        const contactDepth=f===0?.82:.75
        for(let j=0;j<=columns;j++){
          const ang=tau*j/columns,ix=i*(columns+1)+j
          const p=lever.copy(center).addScaledVector(side,Math.cos(ang)*r*knuckle).addScaledVector(normal,Math.sin(ang)*r*contactDepth)
          pos.setXYZ(ix,p.x,p.y,p.z)
          if(bake){
            const tex=project(p)
            uv.setXY(ix,tex.x,tex.y)
          }
        }
        if(i===Math.round(rows*.865)){
          nail.position.copy(center).addScaledVector(normal,-r*contactDepth*.93)
          nail.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(side,tan,normal))
          nail.scale.set(w[3]*.60,Math.min(w[3]*.85,knots[3].distanceTo(knots[2])*.35),w[3]*.10)
        }
      }
      pos.needsUpdate=true;geometry.computeVertexNormals()
    }
  }
  update(80,true)
  return update
}

