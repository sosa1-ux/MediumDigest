import networkx as nx
import requests
import matplotlib.pyplot as plt

url = "https://www.data.va.gov/api/v3/views/95an-zhhy/query.json?accessType=DOWNLOAD"

response = requests.get(url)
data = response.json()

g = nx.Graph()
state_to_counties = {}

for this_county in data:
    fips = str(this_county['fips_code']).zfill(5)
    county_name = this_county['county_name']
    state_name = this_county['state']
    
    total_disability = this_county.get('total_disability_compensation')
    scd_100 = this_county.get('scd_rating_100')

    g.add_node(fips, name=county_name, state=state_name, total_disability_compensation=total_disability, scd_rating_100=scd_100)

    if state_name not in state_to_counties:
        state_to_counties[state_name] = []

    state_to_counties[state_name].append((fips, county_name))

for state_name, counties in state_to_counties.items():
    for i, (left_fips, left_name) in enumerate(counties):
        left_data = g.nodes[left_fips]

        for right_fips, right_name in counties[i + 1:]:
            right_data = g.nodes[right_fips]

            left_total = left_data["total_disability_compensation"]
            right_total = right_data["total_disability_compensation"]
            left_scd = left_data["scd_rating_100"]
            right_scd = right_data["scd_rating_100"]

            if left_total is None or right_total is None:
                continue
            if left_scd is None or right_scd is None:
                continue

            left_total = int(left_total)
            right_total = int(right_total)
            left_scd = int(left_scd)
            right_scd = int(right_scd)

            total_similar = (
                abs(left_total - right_total) <= 0.10 * max(left_total, right_total)
            )
            
            scd_similar = abs(left_scd - right_scd) <= 0.10 * max(left_scd, right_scd)

            if total_similar and scd_similar:
                g.add_edge(left_fips, right_fips)
                print(left_name, "<->", right_name, f"({state_name})")

centrality = nx.eigenvector_centrality(g, max_iter=1000)
top_3 = sorted(centrality.items(), key=lambda pair: pair[1], reverse=True)[:3]

print("\nTop 3 counties by eigenvector centrality")
for fips, score in top_3:
    county = g.nodes[fips]
    print(f"{county['name']}, {county['state']} | {score:.4f}")

# Rank counties by how many matches they have.
ranked_counties = sorted(g.degree(), key=lambda pair: pair[1], reverse=True)
top_10 = ranked_counties[:10]

# Get each county's state from the lists you already built.
county_to_state = {}
for state_name, counties in state_to_counties.items():
    for fips, county_name in counties:
        county_to_state[fips] = state_name

labels = []
counts = []

for fips, match_count in top_10:
    county_name = g.nodes[fips]["name"]
    state_name = county_to_state[fips]
    labels.append(f"{county_name}, {state_name}")
    counts.append(match_count)

plt.figure(figsize=(10, 6))
plt.barh(labels, counts, color="steelblue")
plt.gca().invert_yaxis()
plt.xlabel("Number of matching counties in the same state")
plt.title("Top 10 Counties by VA Disability Similarity Matches")
plt.tight_layout()
plt.savefig("top_10_county_matches.png", dpi=300)
plt.show()
