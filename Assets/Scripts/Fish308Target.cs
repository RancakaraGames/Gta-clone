using UnityEngine;

public sealed class Fish308Target : MonoBehaviour {
 float direction=1f, speed=3f, life=22f;
 bool hit;
 public void Initialize(float moveDirection,float moveSpeed,Color tint) {
  direction=Mathf.Sign(moveDirection); speed=moveSpeed;
  transform.rotation=Quaternion.Euler(0f,direction>0f?90f:-90f,0f);
  foreach(var renderer in GetComponentsInChildren<Renderer>()) {
   if(renderer.gameObject.activeInHierarchy) renderer.material.color=tint;
  }
  var sphere=GetComponent<SphereCollider>();
  if(sphere==null) sphere=gameObject.AddComponent<SphereCollider>();
  sphere.center=new Vector3(0f,0f,1.8f); sphere.radius=1.9f;
  sphere.isTrigger=false;
 }
 void Update() {
  if(hit)return;
  transform.position+=Vector3.right*(direction*speed*Time.deltaTime);
  life-=Time.deltaTime;
  if(life<=0f || Mathf.Abs(transform.position.x)>19f) Destroy(gameObject);
 }
 public void Hit() {
  if(hit)return; hit=true;
  if(FishingGameManager.Instance!=null) FishingGameManager.Instance.AddScore(10);
  Destroy(gameObject);
 }
}
