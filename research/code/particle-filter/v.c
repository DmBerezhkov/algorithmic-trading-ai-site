#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#define NP 2000
#define MAXD 2600
#define MAXC 80
typedef struct{char name[40];int n;int day[MAXD];double o[MAXD],h[MAXD],l[MAXD],c[MAXD],rv[MAXD],r[MAXD],lr[MAXD];int mon[MAXD];}Coin;
static Coin *C;static int nc;
static uint64_t S[4];
static inline uint64_t rotl(uint64_t x,int k){return x<<k|x>>(64-k);}
static inline uint64_t nx(){uint64_t r=rotl(S[1]*5,7)*9,t=S[1]<<17;S[2]^=S[0];S[3]^=S[1];S[1]^=S[2];S[0]^=S[3];S[2]^=t;S[3]=rotl(S[3],45);return r;}
static void seed(uint64_t x){for(int i=0;i<4;i++){x+=0x9e3779b97f4a7c15ull;uint64_t z=x;z=(z^z>>30)*0xbf58476d1ce4e5b9ull;z=(z^z>>27)*0x94d049bb133111ebull;S[i]=z^z>>31;}}
static inline double u01(){return ((nx()>>11)+0.5)*0x1p-53;}
static float U[NP],Z[NP];
static void normals(){for(int i=0;i<NP;i++)U[i]=(float)u01();for(int i=0;i<NP/2;i++){float a=U[i]<1e-12f?1e-12f:U[i],q=sqrtf(-2*logf(a)),w=6.2831853f*U[i+NP/2];Z[i]=q*cosf(w);Z[i+NP/2]=q*sinf(w);}}
static int month(int d){long z=d+719468;long era=z/146097;unsigned doe=z-era*146097,yoe=(doe-doe/1460+doe/36524-doe/146096)/365,doy=doe-(365*yoe+yoe/4-yoe/100),mp=(5*doy+2)/153;int m=mp<10?mp+3:mp-9;int y=yoe+era*400+(m<=2);return y*12+m;}
/* particle filter; f[i]=forecast made at close of day i for day i+1 */
static void pf(Coin*k,int upto,double phi,double s,int tnoise,int range,uint64_t sd,double*f){
  static float h[NP],g[NP],w[NP];double mu=0,sum=0;int cnt=0,started=0;seed(sd);
  for(int i=0;i<k->n&&k->day[i]<=upto;i++){f[i]=-1;if(i==0)continue;sum+=k->r[i]*k->r[i];cnt++;
    if(i<30)continue;
    if(!started||k->mon[i]!=k->mon[i-1])mu=log(sum/cnt+1e-12)-s*s/(2*(1-phi*phi));
    if(!started){normals();float sst=s/sqrt(1-phi*phi);for(int j=0;j<NP;j++)h[j]=mu+sst*Z[j];started=1;}
    float r2=k->r[i]*k->r[i],m=mu,p=phi,ss=s,mx=-1e30f,lr=k->lr[i];int hr=range&&lr>-20;
    if(tnoise)for(int j=0;j<NP;j++)w[j]=-0.5f*h[j]-3.0f*logf(1+r2*expf(-h[j])/3.0f);   /* t5, unit variance */
    else for(int j=0;j<NP;j++)w[j]=-0.5f*h[j]-0.5f*r2*expf(-h[j]);
    if(hr)for(int j=0;j<NP;j++){float e=(lr-0.43f-0.5f*h[j])/0.29f;w[j]-=0.5f*e*e;}
    for(int j=0;j<NP;j++)if(w[j]>mx)mx=w[j];
    double tot=0;for(int j=0;j<NP;j++)w[j]=expf(w[j]-mx);for(int j=0;j<NP;j++)tot+=w[j];
    double st=tot/NP,u=u01()*st,cum=w[0];int a=0;for(int j=0;j<NP;j++){while(cum<u&&a<NP-1)cum+=w[++a];g[j]=h[a];u+=st;}
    normals();double e=0;for(int j=0;j<NP;j++)h[j]=m+p*(g[j]-m)+ss*Z[j];for(int j=0;j<NP;j++)e+=expf(h[j]);f[i]=e/NP;}
}
/* GARCH */
static double gl(const double*r,int n,const double*x,double*last){double a=1/(1+exp(-x[0])),b=1/(1+exp(-x[1]));a=a*.999;b=b*(.999-a);double vb=0;for(int i=1;i<=n;i++)vb+=r[i]*r[i];vb/=n;double om=vb*exp(x[2])*(1-a-b),v=vb,L=0;for(int i=1;i<=n;i++){L+=log(v)+r[i]*r[i]/v;v=om+a*r[i]*r[i]+b*v;}if(last){last[0]=om;last[1]=a;last[2]=b;last[3]=v;}return isfinite(L)?L:1e300;}
static void fit(const double*r,int n,double*x){double P[4][3],F[4];for(int q=0;q<4;q++){memcpy(P[q],x,24);if(q)P[q][q-1]+=.6;F[q]=gl(r,n,P[q],0);}
  for(int it=0;it<250;it++){for(int a=0;a<3;a++)for(int b=a+1;b<4;b++)if(F[b]<F[a]){double t=F[a];F[a]=F[b];F[b]=t;for(int d=0;d<3;d++){t=P[a][d];P[a][d]=P[b][d];P[b][d]=t;}}
    if(F[3]-F[0]<1e-6)break;double c[3],y[3],z[3];for(int d=0;d<3;d++){c[d]=(P[0][d]+P[1][d]+P[2][d])/3;y[d]=2*c[d]-P[3][d];}double fy=gl(r,n,y,0);
    if(fy<F[0]){for(int d=0;d<3;d++)z[d]=3*c[d]-2*P[3][d];double fz=gl(r,n,z,0);if(fz<fy){memcpy(P[3],z,24);F[3]=fz;}else{memcpy(P[3],y,24);F[3]=fy;}}
    else if(fy<F[2]){memcpy(P[3],y,24);F[3]=fy;}
    else{for(int d=0;d<3;d++)z[d]=.5*(c[d]+P[3][d]);double fz=gl(r,n,z,0);if(fz<F[3]){memcpy(P[3],z,24);F[3]=fz;}else for(int q=1;q<4;q++){for(int d=0;d<3;d++)P[q][d]=.5*(P[q][d]+P[0][d]);F[q]=gl(r,n,P[q],0);}}}
  int b=0;for(int q=1;q<4;q++)if(F[q]<F[b])b=q;memcpy(x,P[b],24);}
static void garch(Coin*k,int upto,double*f){double x[3]={-2.2,2.0,0},L[4]={0};int st=0;for(int i=0;i<k->n&&k->day[i]<=upto;i++){f[i]=-1;if(i<119)continue;
    if(!st||k->mon[i]!=k->mon[i-1]){fit(k->r,i,x);gl(k->r,i,x,L);st=1;}else L[3]=L[0]+L[1]*k->r[i]*k->r[i]+L[2]*L[3];f[i]=L[3];}}
static void ewma(Coin*k,int upto,double lam,double*f){double v=0;for(int i=0;i<k->n&&k->day[i]<=upto;i++){f[i]=-1;if(!i)continue;double q=k->r[i]*k->r[i];if(i<=30)v+=q/30;else v=lam*v+(1-lam)*q;if(i>=30)f[i]=v;}}
static void atr(Coin*k,int upto,double*f){for(int i=0;i<k->n&&k->day[i]<=upto;i++){f[i]=-1;if(i<14)continue;double s=0;for(int j=i-13;j<=i;j++){double a=k->h[j]-k->l[j],b=fabs(k->h[j]-k->c[j-1]),c=fabs(k->l[j]-k->c[j-1]);s+=fmax(a,fmax(b,c));}s/=14*k->c[i];f[i]=s*s;}}
int main(int ac,char**av){ /* v file upto mode(tune|final) outfile [phi s t r seeds...] */
  C=calloc(MAXC,sizeof(Coin));FILE*in=fopen(av[1],"r");char tag[4];while(fscanf(in," C %39s %d",C[nc].name,&C[nc].n)==2){Coin*k=&C[nc++];for(int i=0;i<k->n;i++){if(fscanf(in,"%d %lf %lf %lf %lf %lf",&k->day[i],&k->o[i],&k->h[i],&k->l[i],&k->c[i],&k->rv[i])!=6)return 2;k->mon[i]=month(k->day[i]);k->r[i]=i?log(k->c[i]/k->c[i-1]):0;k->lr[i]=k->h[i]>k->l[i]?log(log(k->h[i]/k->l[i])):-99;}}
  int upto=atoi(av[2]);static double F[60][MAXD];FILE*o=fopen(av[4],"w");int tune=!strcmp(av[3],"tune");double PH[3]={.95,.97,.99},SG[4]={.1,.2,.3,.4},LA[3]={.90,.94,.97};
  fprintf(o,"coin,day,rv,atr,ew90,ew94,ew97,garch");
  if(tune)for(int v=0;v<4;v++)for(int a=0;a<3;a++)for(int b=0;b<4;b++)fprintf(o,",pf_%d%d_%g_%g",v&1,v>>1,PH[a],SG[b]);else for(int q=5;q<ac;q++)fprintf(o,",%s",av[q]);fprintf(o,"\n");
  for(int c=0;c<nc;c++){Coin*k=&C[c];int m=0;atr(k,upto,F[m++]);for(int q=0;q<3;q++)ewma(k,upto,LA[q],F[m++]);garch(k,upto,F[m++]);
    if(tune)for(int v=0;v<4;v++)for(int a=0;a<3;a++)for(int b=0;b<4;b++)pf(k,upto,PH[a],SG[b],v&1,v>>1,1000+c,F[m++]);
    else for(int q=5;q<ac;q++){int t,r,sd;double p,s;if(sscanf(av[q],"pf_%1d%1d_%lf_%lf_%d",&t,&r,&p,&s,&sd)!=5)return 3;pf(k,upto,p,s,t,r,1000ull*sd+c,F[m++]);}
    for(int i=119;i+1<k->n&&k->day[i+1]<=upto;i++){if(k->rv[i+1]<=0||k->day[i+1]!=k->day[i]+1)continue;fprintf(o,"%s,%d,%.8g",k->name,k->day[i+1],k->rv[i+1]);for(int q=0;q<m;q++)fprintf(o,",%.8g",F[q][i]);fprintf(o,"\n");}}
  fclose(o);return 0;}
