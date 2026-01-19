import requests

class LichessBroadcaster:
    def __init__(self, token):
        self.token = token
        self.header = {"Authorization": f"Bearer {token}"}
        
    def create_broadcast(self, name, description):
        # API documentation: https://lichess.org/api#tag/Broadcasts
        url = "https://lichess.org/api/broadcast"
        data = {
            "name": name,
            "description": description
        }
        # response = requests.post(url, headers=self.header, data=data)
        # return response.json()
        print(f"Broadcasting to Lichess: {name}")
        return {"id": "dummy_id"}

    def push_fen(self, round_id, fen):
        # url = f"https://lichess.org/api/broadcast/round/{round_id}/push"
        # requests.post(url, headers=self.header, data={"fen": fen})
        print(f"Pushing FEN to Lichess Round {round_id}: {fen}")
