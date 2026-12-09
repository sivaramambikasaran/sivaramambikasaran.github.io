#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <queue>
#include <vector>
using namespace std;
constexpr int N=64*64*48*2;
struct P{int w,b,p,t;}; // t=0 White, 1 Black; a1=0
int id(P s){return (((s.p-8)*64+s.w)*64+s.b)*2+s.t;}
P decode(int i){int t=i%2;i/=2;int b=i%64;i/=64;int w=i%64;return {w,b,i/64+8,t};}
int x(int s){return s%8;}int y(int s){return s/8;}
bool near(int a,int b){return max(abs(x(a)-x(b)),abs(y(a)-y(b)))<=1;}
bool pawnAttack(int p,int b){return y(b)==y(p)+1&&abs(x(b)-x(p))==1;}
bool valid(P s){return s.w!=s.p&&s.b!=s.p&&!near(s.w,s.b)&&!(s.t==0&&pawnAttack(s.p,s.b));}
vector<int> adj(int a){vector<int> v;for(int b=0;b<64;b++)if(a!=b&&near(a,b))v.push_back(b);return v;}
array<vector<int>,64> A;
// -1 terminal draw, -2 terminal White win.
bool ray(int q,int b,int w,bool queen){int dx=x(b)-x(q),dy=y(b)-y(q);if(!(dx==0||dy==0||(queen&&abs(dx)==abs(dy))))return false;int sx=(dx>0)-(dx<0),sy=(dy>0)-(dy<0);for(int c=q+sx+8*sy;c!=b;c+=sx+8*sy)if(c==w)return false;return true;}
int promotion(P s,int q,bool queen){bool escape=false;for(int d:A[s.b]){if(near(d,s.w))continue;if(d==q)return -1;if(!ray(q,d,s.w,queen))escape=true;}return escape||ray(q,s.b,s.w,queen)?-2:-1;}
struct M{int next,from,to;char promo;};
vector<M> moves(P s){vector<M> m;auto add=[&](P a,int f,int d){m.push_back({id(a),f,d,0});};if(s.t==0){for(int d:A[s.w])if(d!=s.p&&!near(d,s.b))add({d,s.b,s.p,1},s.w,d);int d=s.p+8;if(d!=s.w&&d!=s.b){if(d>=56){for(char c: {'q','r','b','n'})m.push_back({c=='q'||c=='r'?promotion(s,d,c=='q'):-1,s.p,d,c});}else{add({s.w,s.b,d,1},s.p,d);if(y(s.p)==1&&d+8!=s.w&&d+8!=s.b)add({s.w,s.b,d+8,1},s.p,d+8);}}}else{for(int d:A[s.b])if(!near(d,s.w)&&!pawnAttack(s.p,d)){if(d==s.p)m.push_back({-1,s.b,d,0});else add({s.w,d,s.p,0},s.b,d);}}return m;}
int main(int argc,char**argv){for(int i=0;i<64;i++)A[i]=adj(i);vector<vector<int>> pred(N);vector<int> remaining(N),dist(N,-1);vector<uint8_t> state(N,0);queue<int> q;int legal=0;auto win=[&](int i,int d){if(state[i]!=2){state[i]=2;dist[i]=d;q.push(i);}};for(int i=0;i<N;i++){P s=decode(i);if(!valid(s))continue;legal++;state[i]=1;auto m=moves(s);remaining[i]=m.size();bool immediate=false;for(auto a:m){if(a.next>=0)pred[a.next].push_back(i);else if(a.next==-2){immediate=true;remaining[i]--;}}if(s.t==0&&immediate)win(i,1);if(s.t==1&&m.empty()&&pawnAttack(s.p,s.b))win(i,0);}
while(!q.empty()){int j=q.front();q.pop();for(int i:pred[j])if(state[i]==1){if(decode(i).t==0)win(i,dist[j]+1);else if(--remaining[i]==0)win(i,dist[j]+1);}}
int wins=0,draws=0,errors=0;for(int i=0;i<N;i++)if(state[i]){P s=decode(i);auto m=moves(s);bool expected=s.t==1;int best=s.t==0?100000:0;if(m.empty())expected=s.t==1&&pawnAttack(s.p,s.b);for(auto a:m){bool w=a.next==-2||(a.next>=0&&state[a.next]==2);if(a.next>=0&&!state[a.next])errors++;if(s.t==0)expected|=w;else expected&=w;if(w){int d=a.next==-2?1:dist[a.next]+1;if(s.t==0)best=min(best,d);else best=max(best,d);}}if(expected!=(state[i]==2))errors++;if(state[i]==2){wins++;if(!m.empty()&&dist[i]!=best)errors++;}else draws++;}
if(errors){cerr<<"Consistency errors: "<<errors<<endl;return 1;}string root=argc>1?argv[1]:".";ofstream out(root+"/bitbase.bin",ios::binary);out.write((char*)state.data(),N);ofstream ds(root+"/distance.bin",ios::binary);for(int d:dist){uint8_t a=d<0?255:d;ds.write((char*)&a,1);}ofstream cand(root+"/candidates.tsv");for(int i=0;i<N;i++)if(state[i]&&x(decode(i).p)<4){P s=decode(i);auto m=moves(s);if(m.size()<3||y(s.p)>5)continue;vector<M> good;for(auto a:m){bool w=a.next==-2||(a.next>=0&&state[a.next]==2);if((s.t==0&&w)||(s.t==1&&!w))good.push_back(a);}if(good.size()!=1)continue;string tag;if(s.t==0&&state[i]==2)tag=good[0].from==s.p?"pawn":"king";else if(s.t==1&&state[i]==1)tag="defence";else continue;P other=s;other.t^=1;bool tempo=valid(other)&&state[id(other)]!=state[i];cand<<i<<'\t'<<tag<<'\t'<<tempo<<'\t'<<dist[i]<<'\t';for(auto a:m)cand<<a.from<<','<<a.to<<','<<(a.promo?a.promo:'-')<<','<<a.next<<';';cand<<'\n';}cout<<"Legal states: "<<legal<<"; White wins: "<<wins<<"; draws: "<<draws<<"; exhaustive Bellman and distance checks: PASS\n";}
