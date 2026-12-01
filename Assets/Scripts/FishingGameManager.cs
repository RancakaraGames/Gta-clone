using UnityEngine;
using UnityEngine.UI;

public sealed class FishingGameManager : MonoBehaviour {
 public static FishingGameManager Instance {get;private set;}
 public Text scoreText, coinText;
 int score;
 int coins=1000;
 void Awake(){Instance=this;Refresh();}
 public void AddScore(int amount){score+=amount;coins+=amount;Refresh();}
 void Refresh(){
  if(scoreText!=null)scoreText.text="SCORE  "+score.ToString("N0");
  if(coinText!=null)coinText.text="COINS  "+coins.ToString("N0");
 }
}
