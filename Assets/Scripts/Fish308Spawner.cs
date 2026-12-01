using UnityEngine;

public sealed class Fish308Spawner : MonoBehaviour {
 public GameObject fishPrefab;
 public float spawnInterval=2.0f;
 float timer=0.5f;
 readonly Color[] tints={new Color(0.35f,0.82f,0.95f),new Color(0.95f,0.63f,0.28f),new Color(0.56f,0.9f,0.55f)};
 void Update(){
  if(fishPrefab==null)return;
  timer-=Time.deltaTime;
  if(timer>0f)return;
  timer=spawnInterval*Random.Range(0.75f,1.3f);
  float direction=Random.value>0.5f?1f:-1f;
  float x=direction>0f?-15f:15f;
  float y=Random.Range(-3.5f,3.8f);
  var fish=Instantiate(fishPrefab,new Vector3(x,y,0f),Quaternion.identity);
  fish.name="Fish308_Target";
  fish.transform.localScale=Vector3.one*0.48f;
  var target=fish.GetComponent<Fish308Target>();
  if(target==null)target=fish.AddComponent<Fish308Target>();
  target.Initialize(direction,Random.Range(2.2f,4.1f),tints[Random.Range(0,tints.Length)]);
 }
}
