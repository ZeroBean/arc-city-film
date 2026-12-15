#include <metal_stdlib>
using namespace metal;
struct Params {
 int width,height,frame,scene;
 float sec,duration,top,bottom;
 float crest,span,dark,steam;
};
constant float pi=3.14159265359;
constant float ar=16./9.;
constant float horizon=.41;
constant float3 cream=float3(1.,.969,.876);
constexpr sampler linearClamp(coord::normalized, address::clamp_to_edge, filter::linear);
float hash2(float2 p) {
 float3 p3=fract(float3(p.xyx)*float3(.1031,.1030,.0973));
 p3+=dot(p3,p3.yzx+33.33);
 return fract((p3.x+p3.y)*p3.z);
}
float noise(float2 v){
 float2 i=floor(v),f=fract(v);f=f*f*(3.-2.*f);
 return mix(mix(hash2(i),hash2(i+float2(1,0)),f.x),mix(hash2(i+float2(0,1)),hash2(i+1.),f.x),f.y);
}
float fbm(float2 p){
 float a=.54,r=0.;
 for(int i=0;i<5;i++){r+=noise(p)*a;p=float2(1.56*p.x+1.37*p.y,-1.37*p.x+1.56*p.y)+5.41;a*=.475;}
 return r;
}
float bell(float u){return exp(-u*u);}
float textMask(texture2d<float> type,float2 uv,float2 center){
 float2 q=(uv-center)*float2(1920./896.,1080./160.)+.5;
 if(any(q<=0.)||any(q>=1.))return 0.;
 float2 d=float2(.42/1792.,.42/320.);
 return .25*(type.sample(linearClamp,q+d).r+type.sample(linearClamp,q-d).r+type.sample(linearClamp,q+d*float2(-1.,1.)).r+type.sample(linearClamp,q+d*float2(1.,-1.)).r);
}
float3 filmSample(texture2d<float> tex,float2 q, float detail){
 float2 s=1./float2(tex.get_width(),tex.get_height());
 float3 here=tex.sample(linearClamp,q).rgb;
 float3 avg=(tex.sample(linearClamp,q+float2(s.x,0)).rgb+
             tex.sample(linearClamp,q-float2(s.x,0)).rgb+
             tex.sample(linearClamp,q+float2(0,s.y)).rgb+
             tex.sample(linearClamp,q-float2(0,s.y)).rgb)*.25;
 return here+detail*(here-avg);
}
float falloff(float2 p){return dot(p-.5,p-.5);}
// Local vapour curls, always behind the horizon. Most of the frames have none at all.
float wisps(float2 p,float t,float offset){
 float2 q=p*float2(10.,4.)+float2(offset,t*.80);
 float2 bend=float2(fbm(q*1.04),fbm(q*.91+5.73))-.5;
 float n=fbm(q*float2(1.93,1.12)+bend*2.);
 return max(0.,n-.485)*(.73+.27*cos(t*.98+14.*p.x+p.y*3.8));
}
constant float3 sunlight=float3(1.,.836,.579);
constant float3 pearl=float3(1.,.941,.807);
float Y(float3 c){return dot(c,float3(.26,.66,.08));}
float oval(float2 p,float2 r){float2 v=p/r;return exp(-dot(v,v));}
float spot(float2 p,float x,float y,float w,float h){
 return oval(p-float2(x,y),float2(w,h));
}
// Roll off highlights in the original colour channels, retaining fine detail.
float3 shine(float3 c,float3 tint,float intensity){
 return c+(1.-c)*tint*(1.-exp(-max(0.,intensity)));
}
float3 sidelight(float3 c,float exposure,float3 tint){
 return c+(c*(1.-.73*c))*exposure*tint;
}
// High-frequency response of glazed, metallic and granular surfaces.
// Nearby samples influence the material mask only, never the colour or focus.
float facet(texture2d<float> plate,float2 q,float3 c){
 float2 e=2.55/float2(plate.get_width(),plate.get_height());
 float3 d=plate.sample(linearClamp,q+e).rgb+plate.sample(linearClamp,q-e).rgb+
   plate.sample(linearClamp,q+e*float2(1.,-1.)).rgb+
   plate.sample(linearClamp,q+e*float2(-1.,1.)).rgb;
 return smoothstep(.009,.165,Y(c)-Y(d)*.25);
}
// Advected low density steam at either side of the hot food, fading away
// before the title. Integrate three layers for parallax through the vapour.
float waft(float2 p,float t,float origin,float seed){
 float y=horizon+.92*(p.x-.5)*(p.x-.5)-p.y;
 if(y<.005||y>.337||abs(p.x-origin)>.233)return 0.;
 float3 ray=float3((p.x-origin)*ar,y,0.);
 float sum=0.;
 for(int i=0;i<3;i++){
   float z=float(i)*.331+seed;
   float h=ray.y-t*(.243+.021*i);
   float a=ray.x-.20*ray.y-.028*sin(19.*h+z*13.)-.034*sin(6.*h+ray.y*8.+z);
   float2 u=float2(a*18.+9.*z,h*11.+z*4.);
   float twist=noise(u*.61+z)-.5;
   float density=noise(u+float2(2.02*twist,.49*twist))+.46*noise(u*1.79+twist);
   sum+=smoothstep(.63,1.21,density)*bell((a+.071*twist)/(.036+.262*ray.y));
 }
 return .54*sum*smoothstep(.007,.046,y)*(1.-smoothstep(.058,.33,y));
}
float2 composition(texture2d<float> tex,float2 p,constant Params &a){
    int i=a.scene;
    float2 size=float2(tex.get_width(),tex.get_height());
    float z=(i==0||i==1||i==2||i==12||i==17||i==19||i==23||i==25||i==34)?1.:1.+.029*a.sec;
    if(i==37)z=1.+.022*smoothstep(.58,4.7,a.sec);
    float w=a.span*size.x;
    float anchor=i==37?.487:horizon;
    float h=min(w/ar,(a.bottom-a.crest-4.)/(1.005-anchor));
    if(i==17)h=930.;if(i==21)h=941.;
    if(i==34)h=664.;
    float2 b=(p-float2(.5,anchor))*float2(w,h)/z+float2(.5*size.x,a.crest);
    // Keep roof finials and the tip of the tower in frame. Use the available
    // height on each side of the horizon instead of cropping into the skyline.
    if(i==39||i==40||i==23){
       float ceiling=i==23?68.:8.;
       float scale=p.y<anchor?(a.crest-a.top-ceiling)/anchor:(a.bottom-a.crest-5.)/(1.-anchor);
       b.y=a.crest+(p.y-anchor)*scale/z;
    }
    float d=b.y-a.top-5.;
    if(d<30.)b.y=a.top+5.+30.*exp((d-30.)/30.);
    return b/size;
}
// Light returns from the river as a ring spreading across the tea.
float3 river(texture2d<float> tex, float2 p, constant Params &a){
    float2 q=composition(tex,p,a);float t=a.sec;
    float y=p.y-horizon-.252*(p.x-.5)*(p.x-.5);
    float wave=smoothstep(-.012,.125,y);
    float2 dp=float2(p.x*9.,y*28.);
    float v=noise(dp*.72+float2(t*.23,-t*.88));
    float phi=6.28*(v*.75+.22*noise(dp*1.2)+y*3.6-t*.74);
    q.y+=wave*(.0054*sin(phi)+.0033*sin(2.24*phi+1.8*v)+.0016*cos(2.*t+86.*y));
    q.x+=wave*.003*cos(1.6*phi-1.14*t);
    float3 c=filmSample(tex,q,.20);
    float glitter=smoothstep(.24,.9,c.r)*wave;
    float g=noise(float2(86.*p.x,228.*p.y)+float2(1.87*t+v,-3.74*t));
    c=sidelight(c,(.38*sin(phi)+.25*sin(10.*v-2.*t))*glitter,sunlight);
    return shine(c,pearl,glitter*(.65*pow(saturate(g*1.15),5.)+.27*bell((phi-.56)/.55)));
}
float3 glaze(texture2d<float> tex,float2 p,constant Params &a){
    int i=a.scene;
    float2 q=composition(tex,p,a);
    float3 c=filmSample(tex,q,(i>=18&&i<=23)?.325:.213);
    float u=saturate(a.sec/max(.04,a.duration-.04));
    float t=.57*u+.43*smoothstep(0.,1.,u),x=p.x,y=p.y,dx=x-.5;
    float edge=horizon+dx*dx*.86, low=smoothstep(edge,edge+.072,y);
    if(i==1){
      float r=length(float2((x-.49)*1.62,(y-.84)*2.76));
      float phase=r-.641*t+.018*noise(p*19.2+t*.22);
      float ring=sin(phase*39.)*bell(phase/.186)*smoothstep(.61,.728,y)*(.177+.61*bell((x-.542)/.088));
      c=filmSample(tex,q+float2(.00021,.0021)*ring,.149);
      c=shine(c,pearl,.073*ring+.111*spot(p,.51+.06*t,.657,.109,.025));
      c=sidelight(c,.118*ring,sunlight);
    }
    if(a.steam>0.){
       // The backlit steam at frame right catches light as the vapour rises.
       float hot=spot(p,.817,.265,.107,.18)*(1.-smoothstep(.422,.486,y));
       float flow=noise(p*float2(17.,9.)+float2(.61*a.sec,1.65*a.sec));
       c=sidelight(c,hot*(flow-.5)*.69,pearl);
       float v=.56*waft(p,a.sec+.31,.36,1.25+.48*i)+waft(p,a.sec+.31,.751,3.15+.21*i);
       v*=smoothstep(.02,.115,abs(dx));
       c=shine(c,float3(1.,.927,.853),v*a.steam*(i==1?.86:1.10));
    }
    if(i==39){
       float pillars=smoothstep(.12,.31,c.r-c.g)*spot(p,.83,.3,.18,.21);
       c=sidelight(c,pillars*(.17*t-.06),sunlight);
    }
    if(y<horizon-.024 && i!=23)return c;
    float warm=smoothstep(.045,.27,c.r-c.b),face=facet(tex,q,c);
    float band=bell((x+.108*(y-.7)-.29-.36*t)/.175);
    float crest=smoothstep(horizon,horizon+.052,y-.65*dx*dx);
    if(i==2||i==3||i==5||i==6||i==7||i==8||i==24||i==26||i==27){
       float m=(i==2||i==7||i==27)?smoothstep(.48,.86,Y(c)):warm;
       float mask=m*band*face*smoothstep(.566,.704,y);
       c=shine(c,pearl,mask*(i==3?.51:.324));
       c=sidelight(c,low*(band-.38)*m*.094,sunlight);
    }
    if(i==9||i==10||i==11||i==12||i==13||i==14||i==32||i==34||i==35||i==36){
       // Local intensity follows relief, not the background.
       float b=bell((x-.28-.375*t+.20*(y-.79)+.045*sin(12.*y+2.*x))/.168);
       float mask=warm;
       if(i==12||i==10)mask=smoothstep(.116,.37,c.g-c.r*.19);
       if(i==14)mask=smoothstep(.22,.55,c.g);
       if(i==36)mask=smoothstep(.32,.82,Y(c));
       if(i==34){b=spot(p,.47+.196*t,.621+.106*t,.15,.113);}
       float m=mask*crest;
       c=shine(c,(i==14||i==36)?pearl:sunlight,m*b*(.073+.59*face));
       c=sidelight(c,m*(b-.33)*(i==11?.23:.142),pearl);
    }
    if(i==15){
       float glint=spot(p,.49,.694+.18*t,.091,.105);
       c=shine(c,sunlight,face*glint*.628);
    }
    if(i==16){
       float rail=.658+.461*dx*dx;
       float brass=bell((y-rail)/.043)*smoothstep(.16,.53,c.g)*warm;
       c=shine(c,sunlight,brass*band*(.325+face*.88));
    }
    if(i==17){
       float mask=spot(p,.253,.841,.065,.061)+spot(p,.746,.841,.065,.061);
       c=shine(c,pearl,mask*face*(.62-.43*cos(t*3.)));
       c=sidelight(c,face*band*low*warm*.12,pearl);
    }
    if(i==18||i==20||i==28||i==29||i==30||i==31){
       float2 v=float2(x*5.54,y*3.7)+1.23*i;
       float leaves=noise(v+float2(.53*t,.06*t))*.64+noise(v*2.63+float2(-t*.34,.28*t))*.36;
       float shade=smoothstep(.4,.753,leaves);
       float area=i==18?spot(p,.267,.69,.309,.333):spot(p,.57,.73,.46,.387);
       c=sidelight(c,low*area*(.086-.33*shade)*(i==18?1.:.735),sunlight);
    }
    if(i==19){
       float panes=smoothstep(.151,.39,c.g)+warm*.25;
       c=sidelight(c,panes*smoothstep(.54,.633,y-.628*dx*dx)*(.43*band-.146),pearl);
    }
    if(i==21){
       float pane=abs(fract((x-.5)*51.45)-.5);
       float sun=spot(p,.174+.212*t,.79,.238,.289);
       c=shine(c,sunlight,sun*warm*(.075+.078*pane+.249*face));
       c=sidelight(c,warm*(sun-.254)*.147,pearl);
    }
    if(i==22||i==23){
       float arc=horizon+.010+dx*dx*(i==22?.664:.86);
       float ray=bell((y-arc-(i==22?.092:.012))/.043);
       c=shine(c,sunlight,ray*band*(.294+.29*face));
       if(i==23){
          c=shine(c,float3(1.,.38,.59),spot(p,.818,.69-.324*t,.042,.154)*smoothstep(.41,.74,c.r)*.534);
          c=shine(c,pearl,face*smoothstep(.867,.985,y)*(.215+.191*cos(91.*x+t*3.)));
       }
    }
    if(i==38||i==40||i==42||i==43||i==44){
        float fleck=noise(p*float2(8.,6.)+float2(.39*t,i))-.5;
        float m=i==43?bell((y-edge)/.051):crest;
        c=sidelight(c,m*(.23*fleck+.08*(band-.42)),sunlight);
        float glint=i==38?smoothstep(.48,.86,Y(c)):warm;
        c=shine(c,pearl,m*face*glint*band*(i==38?.44:.24));
    }
    if(i==41){
        float rail=bell((y-horizon-.012-.46*dx*dx)/.019);
        c=shine(c,sunlight,rail*band*(.16+.32*face));
    }
    if(i==33){
        float light=spot(p,.318+.152*t,.897,.417,.344);
        c=shine(c,float3(1.,.59,.217),light*warm*(.072+.172*sin(t*1.86+.22)));
    }
    return c;
}
// A grain has its own curved cross-section, top glint, germ, and a cast contact shadow.
// Local coordinates are square in screen space, gravity is in frame heights/sec².
float3 grainAt(float3 c,float2 p,float dt){
   float h=0.;
   float ang=.19;
   if(dt<0.){
     h=2.15*dt+1.76*dt*dt;
     ang=.19+dt*5.31;
   }else if(dt<.081){
     float u=dt/.081;
     h=-.033*4.*u*(1.-u);
     ang=.19-.549*u;
   }else if(dt<.138){
     float u=(dt-.081)/.057;
     h=-.005*4.*u*(1.-u);
     ang=-.359+.212*u;
   }else ang=-.147;
   float2 center=float2(.499+.014*smoothstep(-.02,.16,dt)+min(dt,0.)*.076,.479+h+.022*smoothstep(.02,.20,dt));
   float2 v=(p-center)*float2(ar,1.);
   float2 st=float2(dot(v,float2(cos(ang),sin(ang))),dot(v,float2(-sin(ang),cos(ang))));
   st/=float2(.042,.0142);
   st.y+=.14*(st.x*st.x-.42);
   st.y*=1.+.129*st.x;
   float rr=dot(st,st);
   float shadow=spot(p,center.x-.011,.498,.031-min(h,0.)*.04,.011-min(h,0.)*.12)*smoothstep(-.16,.0,h)*(1.-.87*smoothstep(.025,.19,dt));
   c*=1.-.39*shadow;
   if(rr>1.16)return c;
   float z=sqrt(saturate(1.-rr));
   float3 n=normalize(float3(st.x*.51,st.y,z));
   float key=saturate(dot(n,normalize(float3(.71,-.61,.56))));
   float texture=noise(st*float2(16.,6.))-.5;
   float3 rice=mix(float3(.756,.566,.398),float3(.99,.93,.814),.22+key*.6+.15*z);
   rice+=.042*texture+.08*exp(-pow(abs(st.y+.33)*6.,2.))*z;
   rice+=float3(.06,.069,.094)*pow(key,11.);
   rice+=.11*smoothstep(.69,.98,rr);
   rice-=float3(.065,.054,.042)*spot(st,-.681,.24,.196,.23);
   float cover=smoothstep(.015,.192,dt)*smoothstep(.486,.496,p.y+.008*(noise(p*float2(327.,92.))-.5));
   return mix(c,rice,(1.-cover)*(1.-smoothstep(.879,1.085,rr)));
}
// The strokes follow the two written characters. Cobalt pigment sits under the glaze.
float lettering(texture2d<float> brush,float2 uv,float sec){
   if(any(uv<=0.) || any(uv>=1.))return 0.;
   float darkest=1.-brush.sample(linearClamp,uv).r;
   float x=uv.x,y=uv.y;
   float event=0.;
   if(x<.512 && !(x>.366 && y>.56)){
      event=.743+.145*y;
      if(y>.219)event=.858+.217*max(.0,x-.147)/.34;
      if(y>.36 && x<.364)event=1.046+.283*(y-.36)/.63;
   }else{
      if(x<.609 && y<.62)event=1.302+.116*y;
      else if(x<.668)event=1.37+.205*y;
      else if(x<.727)event=1.543+.121*y;
      else if(x<.798)event=1.607+.221*y;
      else if(x<.861)event=1.763+.17*y;
      else event=1.84+.314*y;
   }
   float texture=fbm(uv*float2(96.,57.))-.5;
   return darkest*smoothstep(event-.065,event+.086,sec+texture*.112);
}
// One miniature golden ear of rice echoes the grain that just fell.
float riceEar(float2 p,float sec){
   float2 v=(p-float2(.653,.872))*float2(1.77778,1.);
   if(abs(v.x)>.095||abs(v.y)>.124)return 0.;
   float t=clamp(-v.y/.094,0.,1.);
   float xx=.059*t-.028*t*t;
   float stem=bell((v.x-xx)/.00118)*(1.-smoothstep(-.003,.001,v.y))*smoothstep(-.102,-.094,v.y);
   float g=stem*smoothstep(1.96+t*.34,2.03+t*.34,sec);
   for(int j=0;j<9;j++){
     float a=.285+float(j)*.078;
     float sign=(j%2==0)?1.:-1.;
     float2 at=float2(.059*a-.028*a*a,-.094*a);
     float2 dir=normalize(float2(.32+sign*.745,-1.));
     float2 d=v-at-dir*.009;
     float2 local=float2(dot(d,dir)/.0102,dot(d,float2(-dir.y,dir.x))/.00383);
     float reveal=smoothstep(1.971+.043*j,2.09+.043*j,sec);
     g=max(g,(1.-smoothstep(.68,1.19,dot(local,local)))*reveal);
   }
   return g;
}
float3 bowl(texture2d<float> tex,texture2d<float> brush,float2 uv,constant Params &a){
   float s=a.sec;
   float2 q=composition(tex,uv,a);
   float2 p=(uv-float2(.5,.487))/(1.+.022*smoothstep(.58,4.7,s))+float2(.5,.487);
   float3 c=filmSample(tex,q,.152);
   float shimmer=waft(p-float2(0.,.077),s+.386,.238,2.131)+.7*waft(p-float2(0.,.077),s+.342,.723,4.82);
   c=shine(c,pearl,.104*shimmer*smoothstep(.125,.241,abs(p.x-.5)));
   float release=smoothstep(.4,1.92,s);
   c=sidelight(c,(.144*spot(p,.803-.27*release,.593,.29,.209)-.022)*release,sunlight);
   float3 k=c;
   for(int j=0;j<5;j++) k+=grainAt(c,p,s-.62+.0032*(j-2));
   c=(k-c)*.2;
   float2 st=(p-float2(.485,.817))/float2(.284,.239)+.5;
   float coverage=lettering(brush,st,s);
   float pigment=noise(p*float2(460.,325.))*.24+.62*noise(p*float2(85.,50.));
   float3 blue=(.746+.377*pigment)*float3(.046,.137,.278)*(.56+Y(c)*.68);
   float a1=riceEar(p,s);
   c=mix(c,blue,.972*coverage);
   c=mix(c,float3(.59,.365,.099)+.09*noise(p*149.),a1);
   float gloss=spot(p,.78-.126*smoothstep(1.41,2.72,s),.746,.053,.196);
   c=shine(c,pearl,.126*gloss);
   return c;
}
kernel void render(texture2d<float> tex [[texture(0)]],texture2d<float> title [[texture(1)]],
 texture2d<float> brush [[texture(2)]],texture2d<float> city [[texture(3)]],
 device uchar4* target [[buffer(0)]],constant Params &a [[buffer(1)]],
 uint2 id [[thread_position_in_grid]]){
   float2 uv=(float2(id)+.5)/float2(a.width,a.height);
   float3 c;
   if(a.scene==0)c=river(tex,uv,a);
   else if(a.scene==37)c=bowl(tex,brush,uv,a);
   else c=glaze(tex,uv,a);
   float l=Y(c);
   c=mix(float3(l),c,.934);
   c*=1.006-.132*falloff(uv);
   c=.986*c+.005;
   float2 center=float2(.5,a.scene==37?.349:.165);
   float opacity=a.scene==37?smoothstep(.806,1.339,a.sec):1.;
   float alpha=textMask(title,uv,center)*opacity;
   float sh=textMask(title,uv,center+float2(.00018,.0012))*opacity;
   if(a.scene!=37){
      float2 sub=float2(.5,.24);
      alpha+=textMask(city,uv,sub);
      sh+=textMask(city,uv,sub+float2(.00025,.0017));
   }
   c*=1.-.48*sh*(1.-a.dark);
   c=mix(c,mix(float3(.994,.965,.927),float3(.079,.041,.023),a.dark),alpha);
   c+=(hash2(float2(id)+a.frame*float2(.233,.76))+hash2(float2(id.yx)+.47*a.frame)-1.)*.0065;
   target[id.y*a.width+id.x]=uchar4(float4(saturate(c)*255.+.5,255.));
}
