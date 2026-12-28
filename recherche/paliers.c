// gcc -O3 -march=native -shared -fPIC. Meilleure équipe pour un palier, chance calculée par combinaison exacte des lois
#include <string.h>
#include <math.h>
#include <stdlib.h>
#define LM 200
typedef struct{int n,arcade,nba,cap;const int*pos,*jou,*eq,*adv,*in,*et;const double*pm;const double*mu,*va,*sd;const double*cm,*cf;}G; // pm[n][2][LM], mu/va/sd[n][2]
static double lie(const G*g,int a,int b,int fa,int fb){if(g->nba)return 0;double c=0;if(g->eq[a]==g->eq[b])c=g->cm[g->pos[a]*4+g->pos[b]];else if(g->eq[a]==g->adv[b])c=g->cf[g->pos[a]*4+g->pos[b]];return 2*c*g->sd[a*2+fa]*g->sd[b*2+fb];}
static int ok(const G*g,const int*L){int cl=0,e=0;for(int i=0;i<5;i++){for(int j=0;j<i;j++)if(g->jou[L[i]]==g->jou[L[j]])return 0;cl+=!g->in[L[i]];e+=g->et[L[i]];}return g->nba?e<=g->cap:g->arcade||cl<=1;}
static int conv4(const G*g,const int*L,int q,int k,double*S){static __thread double a[5*LM],b[5*LM];int n=1;a[0]=1;for(int i=0;i<5;i++)if(i!=q){const double*p=g->pm+(L[i]*2+(i==k))*LM;memset(b,0,sizeof(double)*(n+LM));for(int x=0;x<n;x++){double v=a[x];if(v>1e-13)for(int y=0;y<LM;y++)b[x+y]+=v*p[y];}n+=LM-1;memcpy(a,b,sizeof(double)*n);}
 double c=0;for(int x=n-1;x>=0;x--){c+=a[x];S[x]=c;}S[n]=0;return n;}
static double sv(const double*S,int n,double t){if(t<=0)return 1;if(t>=n)return 0;int i=(int)t;double f=t-i;return S[i]*(1-f)+(i+1<=n?S[i+1]:0)*f;}
static double chance(const G*g,const int*L,int q,int k,int y,double T,const double*S,int n){int M[5];memcpy(M,L,20);M[q]=y;double mu=0,va=0,e=0;for(int i=0;i<5;i++){int f=i==k;mu+=g->mu[M[i]*2+f];va+=g->va[M[i]*2+f];for(int j=0;j<i;j++)e+=lie(g,M[i],M[j],f,j==k);}
 double s=sqrt(fmax(.5,1+e/fmax(1,va))),t=mu+(T-.5-mu)/s+.5,r=0;const double*p=g->pm+(y*2+(q==k))*LM;for(int x=0;x<LM;x++)if(p[x]>1e-9)r+=p[x]*sv(S,n,t-x);return r;}
static int place(const G*g,int q,int y){return g->nba||(q<4?g->pos[y]==q:g->pos[y]!=0);}
double eval(const G*g,const int*L,int k,double T){double S[5*LM+2];int n=conv4(g,L,0,k,S);return chance(g,L,0,k,L[0],T,S,n);}
double monte(const G*g,int*L,int*K,double T,const G*h,double plancher){double S[5*LM+2],p=eval(g,L,*K,T);for(int tour=0;tour<25;tour++){double bp=p+1e-7;int bq=-1,by=0,bk=0;for(int k=g->nba?-1:0;k<(g->nba?0:5);k++)for(int q=0;q<5;q++){int n=conv4(g,L,q,k,S);for(int y=0;y<g->n;y++)if(place(g,q,y)){int M[5];memcpy(M,L,20);M[q]=y;if(!ok(g,M))continue;double r=chance(g,L,q,k,y,T,S,n);if(r>bp&&(!h||eval(h,M,k,T)>=plancher)){bp=r;bq=q;by=y;bk=k;}}}
  if(bq<0)break;L[bq]=by;*K=bk;p=bp;}return p;}
double cherche(const G*g,const int*deps,const int*ks,int nd,double T,int*out,int*ko,const G*h,double plancher){double b=-1;for(int d=0;d<nd;d++){int L[5],k=ks[d];memcpy(L,deps+5*d,20);double p=monte(g,L,&k,T,h,plancher);if(p>b){b=p;memcpy(out,L,20);*ko=k;}}return b;}
