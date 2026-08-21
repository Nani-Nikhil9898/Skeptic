import warnings
from dotenv import load_dotenv
from agent.graph import build_graph

load_dotenv()


def main():
    graph = build_graph()

    while(True):
        query = input("Enter your query(0 to exit): ")
        if(query == '0'):
            break
        initial_state = {
            "question": query,
            "results": [],
            "conflicts": [],
            "revision_count": 0,
            "search_round_count": 0,
            "search_call_count": 0
        }

        final_state = graph.invoke(initial_state)
        print(final_state.get("draft"))

    print("----exiting----")


if __name__ == "__main__":
    warnings.filterwarnings("ignore", message="Direct use of automatic function calling")
    main()
